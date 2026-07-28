# Setting up the Meta WhatsApp Business Cloud API

This has to be done by you — it's your Meta account, and Claude can't sign
up for accounts or accept terms on your behalf. Takes about 15 minutes for
the test setup; going live with your own business number later requires
Meta's business verification, which can take longer.

## 1. Create a Meta developer account

1. Go to https://developers.facebook.com and log in with (or create) a
   Facebook account for the business.
2. Click **My Apps > Create App**.
3. Choose **Business** as the app type.
4. Name it something like "Breakthrough Flooring Bot".

## 2. Add the WhatsApp product

1. In the app dashboard, find **WhatsApp** in the product list and click
   **Set up**.
2. This provisions a **test phone number** for free — you can message it
   from your own personal WhatsApp during development, no need to buy a
   number yet.
3. On the **API Setup** page you'll see:
   - **Temporary access token** (valid 24 hours — fine for testing, you'll
     regenerate it or create a permanent one before going live)
   - **Phone number ID**
   These map to `WHATSAPP_ACCESS_TOKEN` and `WHATSAPP_PHONE_NUMBER_ID` in
   `whatsapp-bot/.env`.

## 3. Add your own number as a test recipient

1. Still on the API Setup page, under **To**, click **Manage phone number
   list** and add your personal WhatsApp number.
2. Meta will text you a verification code — enter it.
3. You can now send/receive messages between your phone and the test
   number.

## 4. Pick a verify token

`WHATSAPP_VERIFY_TOKEN` isn't issued by Meta — you make it up yourself
(any random string). You'll enter the same value in two places: your
`.env` file, and the webhook config screen in step 6.

## 5. Run the bot locally and expose it

1. `cd whatsapp-bot && npm install && cp .env.example .env` and fill in
   the values from steps 2 and 4.
2. `npm start` — starts the server on port 3000.
3. In a second terminal, expose it publicly (Meta requires HTTPS and won't
   accept `localhost`):
   ```
   ngrok http 3000
   ```
   (install ngrok first if you don't have it: https://ngrok.com/download)
4. Copy the `https://...ngrok-free.app` URL it gives you.

## 6. Configure the webhook in Meta

1. Back in the App Dashboard, go to **WhatsApp > Configuration**.
2. Click **Edit** next to Webhook.
3. Callback URL: `<your ngrok URL>/webhook`
4. Verify token: the same string you put in `WHATSAPP_VERIFY_TOKEN`.
5. Click **Verify and save** — if the server is running, this should
   succeed immediately (it hits `GET /webhook` and checks the response).
6. Click **Manage** next to Webhook fields and subscribe to **messages**.

## 7. Test it

Send a WhatsApp message to the test number from your phone. You should see
it logged in the server terminal, and get a reply back on WhatsApp.

## Going live later (not needed for testing)

- A permanent (non-24-hour) access token requires creating a **System
  User** under Business Settings and generating a token for it there.
- Sending to numbers other than pre-approved testers, and using your own
  business number instead of Meta's free test number, requires **Business
  Verification** in Meta Business Manager — this is the part that can take
  days and needs real business documents. Worth starting early if you want
  this fully live.
- ngrok URLs change every restart on the free tier — for anything
  persistent you'll want a real deploy target (see `whatsapp-bot/README.md`).
