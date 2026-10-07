import frappe
from frappe import _
from frappe.utils import get_url
from frappe_paystack.utils import (
    charge_authorization,
    from_minor_units,
    initialize_transaction,
    initiate_refund,
    customer_email,
)


def _get_customer():
    contact_name = frappe.db.get_value(
        "Contact Email", {"email_id": frappe.session.user}, "parent"
    )
    if not contact_name:
        frappe.throw("No customer linked to this account")

    customer = frappe.db.get_value(
        "Dynamic Link",
        {"parent": contact_name, "link_doctype": "Customer"},
        "link_name",
    )
    if not customer:
        frappe.throw("No customer linked to this account")

    return customer, contact_name


def _own_card(name, customer):
    """Verify that the card belongs to the current customer"""
    owner = frappe.db.get_value("Paystack Customer Authorization", name, "customer")
    if owner != customer:
        frappe.throw("Not permitted", frappe.PermissionError)
    return True


def _ensure_default(customer):
    """Ensure at least one card is marked as default for the customer"""
    cards = frappe.get_all(
        "Paystack Customer Authorization",
        filters={"customer": customer, "active": 1},
        pluck="name",
    )
    if cards:
        # If there are cards but none are default, make the first one default
        default_count = frappe.db.count(
            "Paystack Customer Authorization",
            filters={"customer": customer, "custom_default": 1, "active": 1},
        )
        if default_count == 0:
            frappe.db.set_value(
                "Paystack Customer Authorization",
                cards[0],
                "custom_default", 1,
            )


def _refund(transaction_id, company):
    """Attempt to refund a transaction - log errors but don't fail the whole flow"""
    try:
        initiate_refund(transaction_id, from_minor_units(transaction_id, "NGN"), "NGN", company)
    except Exception as e:
        frappe.log_error(f"Refund failed for {transaction_id}: {str(e)}", "Payment Methods")
        # Don't throw - refund failures are logged but don't prevent the card from being saved


@frappe.whitelist()
def get_payment_methods():
    customer, _ = _get_customer()
    return frappe.get_all(
        "Paystack Customer Authorization",
        filters={"customer": customer, "active": 1},
        fields=["name", "brand", "card_type", "last4", "exp_month",
                "exp_year", "custom_default"],
        order_by="custom_default desc, creation desc",
    )


@frappe.whitelist()
def set_default_payment_method(name):
    customer, _ = _get_customer()
    _own_card(name, customer)

    frappe.db.set_value(
        "Paystack Customer Authorization",
        {"customer": customer},
        "custom_is_default", 0,
    )
    frappe.db.set_value("Paystack Customer Authorization", name, "custom_default", 1)
    _ensure_default(customer)
    return {"status": "ok"}


@frappe.whitelist()
def remove_payment_method(name):
    customer, _ = _get_customer()
    _own_card(name, customer)

    frappe.db.set_value("Paystack Customer Authorization", name, "active", 0)
    _ensure_default(customer)
    return {"status": "ok"}


@frappe.whitelist()
def start_add_card(customer=None):
    """Start the process of adding a new card to the customer's account.

    Returns a payment gateway reference or authorization URL for the customer
    to complete the card addition process.
    """
    if not customer:
        customer, _ = _get_customer()

    gateway = frappe.get_doc("Paystack Gateway Setting", {"enabled": 1})

    # Generate a unique reference for this card addition session
    reference = f"card_add_{frappe.generate_hash(length=8)}"

    # Get customer email
    email = customer_email(customer)
    if not email:
        frappe.throw("Customer email not found")

    # Initialize transaction - this creates the R1 charge
    try:
        transaction = initialize_transaction(
            amount=100,  # R1 in cents
            email=email,
            reference=reference,
            currency="NGN",
            callback_url=get_url("/portal/api/card-add-callback"),
            metadata={"customer": customer, "purpose": "card_addition"}
        )
    except Exception as e:
        frappe.throw(f"Failed to initialize transaction: {str(e)}")

    return {
        "status": "ok",
        "reference": reference,
        "charge_url": transaction.authorization_url,
        "amount": 100,
        "message": "Please complete the R1 verification charge to add your card"
    }


@frappe.whitelist()
def confirm_add_card(reference):
    """Confirm that a card has been successfully added via Paystack.

    This is called after the customer completes the Paystack checkout process.
    It verifies the transaction and saves the card authorization details.
    """
    # Find the transaction
    transaction = frappe.get_doc("Integration Request", reference)

    if transaction.status == "Completed":
        # Transaction already confirmed
        return {"status": "already_confirmed", "message": "Card already added"}

    if transaction.status == "Failed":
        frappe.throw("Card addition failed - transaction was not successful")

    # Get customer from metadata
    metadata = transaction.request_data or {}
    customer = metadata.get("customer")
    if not customer:
        frappe.throw("Customer not found in transaction metadata")

    # Get the gateway settings
    gateway = frappe.get_doc("Paystack Gateway Setting", {"enabled": 1})

    # Verify the transaction using the Paystack API
    try:
        verification = charge_authorization(
            company=gateway.company,
            email=customer_email(customer),
            amount=from_minor_units(100, "NGN"),  # R1 in major units
            currency="NGN",
            reference=reference,
            authorization_code=metadata.get("authorization_code", ""),
            metadata=metadata
        )
    except Exception as e:
        # If verification fails, try to refund if there was a charge
        _refund(reference, gateway.company)
        frappe.throw(f"Card addition failed - payment verification failed: {str(e)}")

    # If there was a charge, refund it immediately
    if verification.get("status") == "success":
        _refund(reference, gateway.company)

    # Save the card authorization
    # Check if we already have a card with this signature/authorization_code
    existing_auth = frappe.get_doc(
        "Paystack Customer Authorization",
        {
            "customer": customer,
            "active": 1,
            "$or": [
                {"signature": verification.get("signature")},
                {"authorization_code": verification.get("authorization_code")},
            ]
        }
    )

    if existing_auth:
        # Card already exists - update it
        existing_auth.last4 = verification.get("card", {}).get("last4")
        existing_auth.brand = verification.get("card", {}).get("brand")
        existing_auth.card_type = verification.get("card", {}).get("type")
        existing_auth.exp_month = verification.get("card", {}).get("exp_month")
        existing_auth.exp_year = verification.get("card", {}).get("exp_year")
        existing_auth.customer = customer
        existing_auth.signature = verification.get("signature")
        existing_auth.authorization_code = verification.get("authorization_code")
        existing_auth.active = 1
        existing_auth.custom_default = False  # Don't override existing default
        existing_auth.save(ignore_permissions=True)

        # Ensure there's a default
        _ensure_default(customer)

        return {
            "status": "already_exists",
            "message": "Card already exists in your account",
            "authorization": existing_auth.as_dict()
        }

    # Create new card authorization
    auth = frappe.get_doc({
        "doctype": "Paystack Customer Authorization",
        "customer": customer,
        "signature": verification.get("signature"),
        "authorization_code": verification.get("authorization_code"),
        "last4": verification.get("card", {}).get("last4"),
        "brand": verification.get("card", {}).get("brand"),
        "card_type": verification.get("card", {}).get("type"),
        "exp_month": verification.get("card", {}).get("exp_month"),
        "exp_year": verification.get("card", {}).get("exp_year"),
        "active": 1,
        "reusable": 1,
        "custom_default": False,
    })
    auth.insert(ignore_permissions=True)

    # Ensure there's a default
    _ensure_default(customer)

    # Update transaction status
    transaction.status = "Completed"
    transaction.save(ignore_permissions=True)

    return {
        "status": "success",
        "message": "Card added successfully",
        "authorization": auth.as_dict()
    }


@frappe.whitelist()
def get_card_details(authorization_code):
    """Get details for a specific card authorization"""
    auth = frappe.get_doc("Paystack Customer Authorization", authorization_code)

    # Verify the customer owns this card
    customer, _ = _get_customer()
    if auth.customer != customer:
        frappe.throw("Not permitted", frappe.PermissionError)

    # Get the authorization code with password field
    auth_data = auth.as_dict()
    if "authorization_code" in auth_data:
        # For password fields, use get_password()
        auth_data["authorization_code"] = auth.get_password("authorization_code")

    return auth_data


@frappe.whitelist()
def get_notification_preferences(customer=None):
    """Get notification preferences for the current customer"""
    if not customer:
        customer, _ = _get_customer()

    doc = frappe.get_doc("Portal Notification Preference", customer)
    if doc.name:
        return {
            "customer": doc.customer,
            "visit_reminders_email": doc.get("visit_reminders_email", False),
            "visit_reminders_whatsapp": doc.get("visit_reminders_whatsapp", False),
            "crew_on_the_way_email": doc.get("crew_on_the_way_email", False),
            "crew_on_the_way_whatsapp": doc.get("crew_on_the_way_whatsapp", False),
            "visit_completed_email": doc.get("visit_completed_email", False),
            "visit_completed_whatsapp": doc.get("visit_completed_whatsapp", False),
            "invoice_payment_email": doc.get("invoice_payment_email", False),
            "invoice_payment_whatsapp": doc.get("invoice_payment_whatsapp", False),
            "promos_offers_email": doc.get("promos_offers_email", False),
            "promos_offers_whatsapp": doc.get("promos_offers_whatsapp", False),
        }

    # Return default preferences if none exist
    return {
        "customer": customer,
        "visit_reminders_email": False,
        "visit_reminders_whatsapp": False,
        "crew_on_the_way_email": False,
        "crew_on_the_way_whatsapp": False,
        "visit_completed_email": False,
        "visit_completed_whatsapp": False,
        "invoice_payment_email": False,
        "invoice_payment_whatsapp": False,
        "promos_offers_email": False,
        "promos_offers_whatsapp": False,
    }


@frappe.whitelist()
def save_notification_preferences(preferences):
    """Save notification preferences for the current customer"""
    customer = preferences.get("customer")
    if not customer:
        customer, _ = _get_customer()

    doc = frappe.get_doc("Portal Notification Preference", customer)
    if not doc.name:
        doc = frappe.get_doc({
            "doctype": "Portal Notification Preference",
            "customer": customer,
        })

    # Update all preference fields
    doc.visit_reminders_email = preferences.get("visit_reminders_email", False)
    doc.visit_reminders_whatsapp = preferences.get("visit_reminders_whatsapp", False)
    doc.crew_on_the_way_email = preferences.get("crew_on_the_way_email", False)
    doc.crew_on_the_way_whatsapp = preferences.get("crew_on_the_way_whatsapp", False)
    doc.visit_completed_email = preferences.get("visit_completed_email", False)
    doc.visit_completed_whatsapp = preferences.get("visit_completed_whatsapp", False)
    doc.invoice_payment_email = preferences.get("invoice_payment_email", False)
    doc.invoice_payment_whatsapp = preferences.get("invoice_payment_whatsapp", False)
    doc.promos_offers_email = preferences.get("promos_offers_email", False)
    doc.promos_offers_whatsapp = preferences.get("promos_offers_whatsapp", False)

    doc.save(ignore_permissions=True)
    return {"status": "ok"}


@frappe.whitelist()
def get_profile():
    customer, contact_name = _get_customer()
    contact = frappe.get_doc("Contact", contact_name)
    return {
        "full_name": f"{contact.first_name} {contact.last_name or ''}".strip(),
        "email": frappe.session.user,
        "phone": contact.mobile_no or contact.phone,
        "birthday": contact.get("custom_birthday"),
        "customer_since": frappe.db.get_value("Customer", customer, "creation"),
    }


@frappe.whitelist()
def update_profile(first_name=None, last_name=None, phone=None, birthday=None):
    customer, contact_name = _get_customer()
    contact = frappe.get_doc("Contact", contact_name)

    if first_name:
        contact.first_name = first_name
    if last_name is not None:
        contact.last_name = last_name
    if phone:
        contact.mobile_no = phone
    if birthday is not None:
        contact.custom_birthday = birthday

    contact.save(ignore_permissions=True)
    return {"status": "ok"}


@frappe.whitelist()
def get_service_plans():
    customer, _ = _get_customer()
    return frappe.get_all(
        "Service Plan",
        filters={"customer": customer, "status": "Active"},
        fields=["name", "service_item", "frequency", "price_per_visit",
                "next_billing_date", "status"],
        order_by="creation desc",
    )


@frappe.whitelist()
def create_service_plan(service_address=None, service_item=None,
                         frequency=None, price_per_visit=None, next_billing_date=None,
                         status=None):
    customer, _ = _get_customer()

    doc = frappe.get_doc({
        "doctype": "Service Plan",
        "customer": customer,
        "service_address": service_address,
        "service_item": service_item,
        "frequency": frequency,
        "price_per_visit": price_per_visit,
        "next_billing_date": next_billing_date,
        "status": status or "Active",
    })
    doc.insert(ignore_permissions=True)
    return {"status": "ok", "name": doc.name}


@frappe.whitelist()
def get_service_visits():
    customer, _ = _get_customer()
    return frappe.get_all(
        "Service Visit",
        filters={"customer": customer},
        fields=["name", "service_plan", "scheduled_date", "status",
                "crew_lead", "reason_code", "checklist", "photos"],
        order_by="scheduled_date desc",
    )


@frappe.whitelist()
def update_service_visit(name, status=None, crew_lead=None, checklist=None,
                         photos=None, reason_code=None, clock_in=None, clock_out=None):
    visit = frappe.get_doc("Service Visit", name)

    if status is not None:
        visit.status = status
    if crew_lead is not None:
        visit.crew_lead = crew_lead
    if checklist is not None:
        visit.checklist = checklist
    if photos is not None:
        visit.photos = photos
    if reason_code is not None:
        visit.reason_code = reason_code
    if clock_in is not None:
        visit.clock_in = clock_in
    if clock_out is not None:
        visit.clock_out = clock_out

    visit.save(ignore_permissions=True)
    return {"status": "ok"}


@frappe.whitelist()
def get_issues():
    customer, _ = _get_customer()
    return frappe.get_all(
        "Issue",
        filters={"owner": frappe.session.user, "customer": customer},
        fields=["name", "subject", "description", "status", "priority",
                "creation", "modified"],
        order_by="creation desc",
    )


@frappe.whitelist()
def create_issue(subject=None, description=None, status=None, priority=None):
    customer, _ = _get_customer()

    doc = frappe.get_doc({
        "doctype": "Issue",
        "subject": subject,
        "description": description,
        "status": status or "Open",
        "priority": priority or "Medium",
        "customer": customer,
        "owner": frappe.session.user,
    })
    doc.insert(ignore_permissions=True)
    return {"status": "ok", "name": doc.name}


@frappe.whitelist()
def update_issue(name, status=None, priority=None, description=None):
    issue = frappe.get_doc("Issue", name)

    if status is not None:
        issue.status = status
    if priority is not None:
        issue.priority = priority
    if description is not None:
        issue.description = description

    issue.save(ignore_permissions=True)
    return {"status": "ok"}


@frappe.whitelist()
def close_issue(name):
    issue = frappe.get_doc("Issue", name)
    issue.status = "Closed"
    issue.save(ignore_permissions=True)
    return {"status": "ok"}


@frappe.whitelist()
def get_reviews():
    customer, _ = _get_customer()
    return frappe.get_all(
        "Review",
        filters={"customer": customer},
        fields=["name", "rating", "comment", "service_name",
                "customer_name", "date", "photos"],
        order_by="creation desc",
    )


@frappe.whitelist()
def create_review(rating=None, comment=None, service_name=None,
                        customer_name=None, photos=None, date=None):
    customer, _ = _get_customer()

    doc = frappe.get_doc({
        "doctype": "Review",
        "rating": rating,
        "comment": comment,
        "service_name": service_name,
        "customer_name": customer_name,
        "photos": photos,
        "date": date or frappe.utils.now_datetime(),
        "customer": customer,
    })
    doc.insert(ignore_permissions=True)
    return {"status": "ok", "name": doc.name}