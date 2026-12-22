#!/usr/bin/env bash
# The QA test users on a .local site: an existing customer, a staff user, and the offer a new customer signs up on.
# Safe to run twice. No password is written anywhere: log in with portal.tests.dev_session.make_session, or export
# QA_EXISTING_PASSWORD and QA_STAFF_PASSWORD first for a password login.
set -euo pipefail
site="${1:-evergro.local}"
case "$site" in
	*.local) ;;
	*) echo "Refusing to run on $site: only .local sites." >&2; exit 1 ;;
esac
cd "$(dirname "$0")/../../.."
if [[ "${2:-}" == "--reset-new-customer" ]]; then
	bench --site "$site" execute portal.tests.qa_users.reset_new_customer
else
	bench --site "$site" execute portal.tests.qa_users.seed
fi
