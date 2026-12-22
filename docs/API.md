# API
Run the backend and visit http://127.0.0.1:8765/docs for generated schemas. All writes require x-dental: 1. POST /api/v1/auth/login with a JSON password field (empty in demo) and retain the dg cookie. GET /api/v1/cases/1 then POST the edited object to /api/v1/verification/run?id=1. POST /api/v1/reviews?id=1 with status Reviewed and an optional comment. GET /api/v1/reports/1/pdf. Multipart uploads use the file field. See test_flow.py for executable examples. Swagger does not automatically add the custom header.

POST /api/v1/conditions/{key} returns whole-image prompts and withheld categories. This endpoint does not change the patient file or adjudicate a claim.
