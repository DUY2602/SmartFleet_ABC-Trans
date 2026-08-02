# JavaScript

`order_form.js` progressively enhances order entry with optional GoGoDuk location suggestions,
clarification help, and duplicate-submit prevention. Failed suggestion requests display a friendly
message without exposing exception details.

The form still works without JavaScript. Validation, authorization, assessment, and all other
business rules remain authoritative in Flask/FastAPI services.
