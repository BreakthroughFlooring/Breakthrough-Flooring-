// Creates a Google Doc from transcript text inside the Meetings folder.
//
// This is NOT a standalone Node script like the other automations — it
// documents the shape of the call a Claude Code task makes using the
// already-connected Google Drive tool, since Doc creation goes through
// that MCP connector rather than a public Google API this script could
// call directly with its own credentials.
//
// Reference for whoever (Claude, in a scheduled task) does this:
//
//   create_file({
//     title: "<Meeting title> - <Zoom|Google Meet> - <YYYY-MM-DD>",
//     parentId: "1eIVHhboF1XNMLZJ3jz53Xe787vzRL_s0", // Meetings folder
//     textContent: "<full transcript text>",
//     contentMimeType: "text/plain",
//     // omit disableConversionToGoogleType so it converts to a real Google Doc
//   })
//
// MEETINGS_FOLDER_ID is exported so any future script/task references the
// same constant instead of a hardcoded string scattered across files.
module.exports = {
  MEETINGS_FOLDER_ID: '1eIVHhboF1XNMLZJ3jz53Xe787vzRL_s0',
};
