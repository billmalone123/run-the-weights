// Mail adapter for sign in emails. Every sender has one method, send({ to, subject, text }).
// Today: a dedicated Gmail account over SMTP with an app password (nodemailer). To move to Resend later, add a
// resendMail(env) here with the same send() and pick it in api/account.js; nothing else changes.
// Only the fixed sign in template is ever sent; no user text goes into an email.
'use strict';
function gmailMail(env) {
  var transport = null;
  return {
    send: function(m) {
      if (!transport) {
        var nodemailer = require('nodemailer');
        transport = nodemailer.createTransport({ service: 'gmail', auth: { user: env.GMAIL_USER, pass: env.GMAIL_APP_PASSWORD } });
      }
      return transport.sendMail({ from: env.MAIL_FROM, to: m.to, subject: m.subject, text: m.text });
    }
  };
}
module.exports = { gmailMail: gmailMail };
