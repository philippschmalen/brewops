# Reception screen is a separate static page, not a trimmed staff dashboard

Visitors see a monitor in reception, and error codes and descale notes on machine cards mean nothing to them. Facilities and the office manager still need that detail (tickets 001, 003), so instead of stripping the cards on the shared dashboard we serve a separate `reception.html` that reuses `app.js` and `style.css`, selected by `data-view="reception"` on `<body>`. Upkeep data is hidden in the UI only; the API is unchanged and unauthenticated, so this is presentation, not access control.

## Considered Options

- **Strip upkeep from the shared dashboard** (the literal ask in the issue): breaks staff workflows.
- **Query switch (`?view=reception`) or a backend `/reception` route**: more routing for no gain over a bookmarkable static file.
- **Server-side redaction of upkeep data**: out of scope; there is no auth, and the app is internal.
