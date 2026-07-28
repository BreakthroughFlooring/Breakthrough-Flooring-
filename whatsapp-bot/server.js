require('dotenv').config();
const express = require('express');
const { sendText } = require('./lib/whatsappClient');

const app = express();
app.use(express.json());

const PORT = process.env.PORT || 3000;
const VERIFY_TOKEN = process.env.WHATSAPP_VERIFY_TOKEN;

// Meta calls this once when you save the webhook URL in the App Dashboard.
app.get('/webhook', (req, res) => {
  const mode = req.query['hub.mode'];
  const token = req.query['hub.verify_token'];
  const challenge = req.query['hub.challenge'];

  if (mode === 'subscribe' && token === VERIFY_TOKEN) {
    return res.status(200).send(challenge);
  }
  return res.sendStatus(403);
});

// Meta POSTs here for every inbound message/status update.
app.post('/webhook', async (req, res) => {
  // Ack immediately — Meta retries aggressively if this is slow or non-2xx.
  res.sendStatus(200);

  const entry = req.body.entry?.[0];
  const change = entry?.changes?.[0]?.value;
  const message = change?.messages?.[0];
  if (!message) return; // status callback, not a user message

  const from = message.from;
  const text = message.text?.body;
  console.log(`Inbound WhatsApp message from ${from}: ${text}`);

  // Placeholder reply so the round trip is provable end-to-end.
  // Replace this with real logic (routing to Claude, a command parser,
  // whatever "talk to us" should mean) once the wiring is confirmed working.
  try {
    await sendText(from, `Got it: "${text}"`);
  } catch (err) {
    console.error('Failed to send WhatsApp reply:', err.message);
  }
});

app.listen(PORT, () => {
  console.log(`WhatsApp bot listening on port ${PORT}`);
});
