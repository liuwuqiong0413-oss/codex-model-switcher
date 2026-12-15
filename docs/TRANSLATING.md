# Translating the panel

The source of truth is locales/en-US.json. Simplified Chinese must match every key. The eight preview locales have translated navigation and selected controls and fall back per message to English. All translations are unreviewed by native speakers.

1. Edit a UTF-8 JSON dictionary. Use short action verbs. Do not insert markup, real credentials, machine paths or prompts requesting broader permissions.
2. Keep the exact variable names in braces, format tokens, leading and trailing spaces and required newlines. Maintain the distinction between configured, pending and actually running.
3. Use plural keys models.one and models.other. Russian also uses models.few and models.many. Counts are integers. Timestamps use Windows regional date and time formatting. Protocol IDs and data keys are never translated.
4. Run python tools/check_locales.py and python tests/layout.py. Check keyboard navigation, high scaling, both themes and the consent wording. Provide sanitized screenshots and note the locale and review status.
5. For a new language, add its native name, Windows locale mapping, plural rules and a translation of preview. Do not claim native review until an independent fluent reviewer checks it.

Change language in Preferences. The panel redraws immediately. The assistant reads the saved language on each request. Static plugin directory metadata and the skill have separate English source files. OS-provided dialogs follow the Windows display language.
