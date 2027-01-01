# Show jobs and GPUs without a real GPU

[Index](../00%20INDEX.md) · Learn

- With the **practice database** and `demo_data.py --live` you have 8 GPUs, one active rental, a queue with 3 jobs, and the job `live-resnet-demo`, which prints a new loss every 5 seconds. See [Run the project locally](../1%20Start/Run%20the%20project%20locally.md).
- With the **hosted database** the GPUs are online only while a host's worker runs on a PC with an NVIDIA GPU.
- The **New job** form reads files from Google Drive. The practice data has no Drive connection, so the form shows an error instead of files. For a full run use the hosted database with your own Google account, a workspace and an active rental.
- In practice mode, buttons that need a worker behave like this: **Stop job** works for `live-resnet-demo` after about 5 seconds, and waiting jobs never start.
- **AI estimates** need internet and the Gemini key in `.env`. Without them use [Use a formula when Gemini is not available](../6%20F4%20AI%20Estimation/F4%20Use%20a%20formula%20when%20Gemini%20is%20not%20available.md).

To test a rule without the page, use Swagger or a small pytest: [Test the API (Swagger, Postman) and run the tests](../3%20Learn/Test%20the%20API%20Swagger%20Postman%20and%20run%20the%20tests.md).

---

Search words: demo no gpu offline simulate worker telemetry running job practice live

<!-- made by _build/build.py, edits here are lost -->
