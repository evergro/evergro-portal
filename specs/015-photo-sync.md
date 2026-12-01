# Photos stay in step

Date: 2026-11-28
Status: **Done** (2026-11-28). Fixed 2026-12-01 (`fix/owner-review-2026-12-01`): a photo the customer uploads in the portal now spreads too. Asked by the owner on 2026-11-28, built on the spec 006 branch.

## Problem

A person's photo lives in four places: the `User` (`user_image`), their `Contact`, their `Customer` and the `Lead` they started as (`image` on each). Staff add a photo in one place and the others stay empty, so the portal, Desk and CRM show different faces or none.

## Goal

When a photo is added to one of these records, every linked record that has no photo yet gets the same photo. A photo that is already there is never replaced.

## Decisions

| # | Decision | Choice |
| :--- | :--- | :--- |
| 1 | When | On save of `User`, `Contact`, `Customer` or `Lead`, when its image field changed and is not empty (`doc_events` `on_update`). Removing a photo spreads nothing |
| 2 | Only empty slots | A linked record with a photo keeps it. Owner's rule |
| 3 | Who is linked | User and Contact by `Contact.user`; User and Customer by the Customer's **Portal Users**; Contact and Customer or Lead by the Contact's links; Customer and Lead by `Customer.lead_name`. A person's photo follows these links from record to record |
| 4 | Business customers | A person's photo never goes to a `Company` customer, and the search never passes through one, so a colleague never gets someone else's face. A photo added to a `Company` customer (the logo) goes only to that company's own Portal Users, linked Contacts and Lead that have no photo. Owner's choice 2026-11-28 |
| 5 | Private photos | A private file is only served for the record it is attached to, so each record that receives a private photo gets its own `File` row for the same file (as the spec 003 patch does). One helper does it for both |
| 6 | No loops | The copies are written with `frappe.db.set_value`, which runs no hooks, so a copy never starts another sync |

## Phases

### Phase 1: the sync

- `portal/services/photo_sync.py`: find the linked records, fill the empty ones, attach private copies. Hooks in `hooks.py`. The spec 003 patch uses the same private-copy helper.
- Backend tests: a User photo fills an empty Contact, Individual Customer and Lead; a filled one keeps its photo; a person's photo skips a Company customer and that company's other people; a Company photo fills its people with no photo; a private photo gets a File row on each record it reaches; clearing a photo spreads nothing.
- Hand check in Desk: add a photo to a Customer and see the User and Contact take it.

## Out of scope

- Replacing a photo that is already there, and removing photos.
- Replacing a photo that a customer changes later in the portal: the linked records keep the first one (Decision 2).

## Progress

- [x] Phase 1 (2026-11-28)
  - `portal/services/photo_sync.py` (`sync_photo`), run by `doc_events` `on_update` for the four doctypes. A person's photo follows the links record to record; a `Company` customer is never a target and never passed through. A `Company` customer's own photo goes one step, to its Portal Users, linked Contacts and Lead.
  - The private-copy helper `attach_private_copy` is shared: the spec 003 patch `copy_contact_profile_to_user` now uses it instead of its own copy. Its 5 tests still pass.
  - Tests: `test_photo_sync.py` 7 tests (a User photo fills Contact, Customer and Lead; it works from the Lead too; a photo that is there is kept; a person's photo skips the business and the colleague; a business logo fills its people with no photo and not the person's own customer; clearing spreads nothing; a private photo gets a File row on each record). Mutation checks: with the hook removed 8 checks fail; without the business-customer guard the colleague test fails. Backend suite 119 passed.
  - Hand check: a photo saved on the demo Customer filled the person's User and Contact, and the other demo customer stayed empty (then cleared again, because the demo photo address has no file). The demo staff login has no write access to Customer, so the save was run as Administrator through `doc.save()`, the same server path Desk uses.
- 2026-12-01 (owner review: "photo sync does not work"). Reproduced on `evergro.local`: a Customer photo saved in Desk still spreads, but the owner's photo uploaded in the portal (User `gomolemomsayi@gmail.com`, 08:03) reached neither the Contact nor the customers. Root cause: `save_profile_picture` writes `User.user_image` with `frappe.db.set_value`, which runs no `on_update` hook, so `sync_photo` never ran for portal uploads. The Error Log's "Error Attaching File" rows are from the backend tests' made-up file paths, not from this. Fix: the spreading moved to `spread_photo(doctype, name, file_url)`, which the hook and the portal upload both call. Test: `test_profile_picture.test_a_portal_picture_fills_the_linked_records_that_have_none` (fails without the fix). Nothing depends on production. The owner's own Contact stays empty until the photo is uploaded again (the fix does not back-fill).
