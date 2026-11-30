import smtplib
import unittest
from unittest.mock import patch, MagicMock

import contact_api as api


class SMTPTransportTests(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(smtp_host='smtps.udag.de', smtp_port=465,
                        smtp_user='test@example.invalid', smtp_password='test')

    @patch.object(api.smtplib, 'SMTP')
    @patch.object(api.smtplib, 'SMTP_SSL')
    def test_disconnect_falls_back_to_starttls(self, ssl_smtp, plain_smtp):
        ssl_smtp.return_value.login.side_effect = smtplib.SMTPServerDisconnected('test')
        result = api.connect_smtp(self.cfg)
        self.assertIs(result, plain_smtp.return_value)
        ssl_smtp.return_value.close.assert_called_once()
        plain_smtp.return_value.starttls.assert_called_once()
        plain_smtp.return_value.login.assert_called_once_with('test@example.invalid', 'test')
        self.assertEqual(plain_smtp.call_args.args[1], 587)

    @patch.object(api.smtplib, 'SMTP')
    @patch.object(api.smtplib, 'SMTP_SSL')
    def test_bad_credentials_do_not_retry(self, ssl_smtp, plain_smtp):
        ssl_smtp.return_value.login.side_effect = smtplib.SMTPAuthenticationError(535, b'test')
        with self.assertRaises(smtplib.SMTPAuthenticationError):
            api.connect_smtp(self.cfg)
        plain_smtp.assert_not_called()
        ssl_smtp.return_value.close.assert_called_once()

    @patch.object(api.smtplib, 'SMTP')
    @patch.object(api.smtplib, 'SMTP_SSL')
    def test_success_uses_primary(self, ssl_smtp, plain_smtp):
        self.assertIs(api.connect_smtp(self.cfg), ssl_smtp.return_value)
        plain_smtp.assert_not_called()

    @patch.object(api.smtplib, 'SMTP')
    @patch.object(api.smtplib, 'SMTP_SSL')
    def test_tls_failure_does_not_send_credentials(self, ssl_smtp, plain_smtp):
        ssl_smtp.return_value.login.side_effect = smtplib.SMTPServerDisconnected('test')
        plain_smtp.return_value.starttls.side_effect = smtplib.SMTPNotSupportedError('test')
        with self.assertRaises(smtplib.SMTPNotSupportedError):
            api.connect_smtp(self.cfg)
        plain_smtp.return_value.login.assert_not_called()


if __name__ == '__main__':
    unittest.main()
