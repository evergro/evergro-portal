"""Makes the VAPID key pair for our own Web Push once (spec 044). Safe twice: existing keys are kept."""

from portal.services import push


def execute():
	push.make_keys()
