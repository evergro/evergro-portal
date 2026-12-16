// The old WordPress site lived on this domain and left large keys in each browser's localStorage.
// They fill the quota, so Frappe cannot cache a doctype and a Sales Invoice list shows "Submitted".
(function () {
	const exact = ["starter-templates-onboarding", "elementor", "e_globals", "siq_embed", "page_info", "onboardingStatus"];
	const prefixes = ["pagelayer_"];
	Object.keys(localStorage).forEach((key) => {
		if (exact.includes(key) || prefixes.some((prefix) => key.startsWith(prefix)) || /^mp_.*_mixpanel$/.test(key)) localStorage.removeItem(key);
	});
})();
