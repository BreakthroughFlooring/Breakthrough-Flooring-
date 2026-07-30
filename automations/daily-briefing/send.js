// Sends the day's briefing text over WhatsApp.
//
// This is deliberately standalone (doesn't import whatsapp-bot/) because it
// runs in a different context: a scheduled Claude Code task, not the
// always-on webhook server. See README.md in this folder for how the two
// fit together.
//
// Usage:
//   node send.js "Today's briefing: ..."
//   echo "Today's briefing: ..." | node send.js
require('dotenv').config();

const GRAPH_VERSION = 'v20.0';

function requireEnv(name) {
  const value = process.env[name];
  if (!value) {
    throw new Error(`Missing required env var: ${name}`);
  }
  return value;
}

async function sendText(to, body) {
  const token = requireEnv('WHATSAPP_ACCESS_TOKEN');
  const phoneNumberId = requireEnv('WHATSAPP_PHONE_NUMBER_ID');

  const res = await fetch(
    `https://graph.facebook.com/${GRAPH_VERSION}/${phoneNumberId}/messages`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        messaging_product: 'whatsapp',
        to,
        type: 'text',
        text: { body },
      }),
    }
  );

  const data = await res.json();
  if (!res.ok) {
    throw new Error(`WhatsApp send failed (${res.status}): ${JSON.stringify(data)}`);
  }
  return data;
}

async function readStdin() {
  const chunks = [];
  for await (const chunk of process.stdin) chunks.push(chunk);
  return Buffer.concat(chunks).toString('utf8').trim();
}

async function main() {
  const argText = process.argv.slice(2).join(' ').trim();
  const text = argText || (await readStdin());

  if (!text) {
    console.error('No briefing text provided (pass as an argument or pipe via stdin).');
    process.exit(1);
  }

  const to = requireEnv('OWNER_WHATSAPP_NUMBER');
  await sendText(to, text);
  console.log('Briefing sent.');
}

main().catch((err) => {
  console.error(err.message);
  process.exit(1);
});
