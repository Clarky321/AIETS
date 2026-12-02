import argparse
import json
import unittest
from unittest.mock import patch

from project import parser_for_project
from project_runtime import ProjectError, Stack, port_from_output, redact
from smoke import base_url


class ProjectTests(unittest.TestCase):
    def test_published_port_is_loopback_and_resolved(self):
        self.assertEqual(port_from_output("127.0.0.1:49152\n"), 49152)
        for value in ("0.0.0.0:8080", "127.0.0.1:0", "[::]:8080", ""):
            with self.subTest(value=value), self.assertRaises(ProjectError):
                port_from_output(value)

    def test_reports_never_print_configured_secret_values(self):
        output = "known qa-value, token: abc, Authorization: Bearer another"
        self.assertEqual(
            redact(output, ("qa-value",)),
            "known [redacted], token: [redacted], Authorization: Bearer [redacted]",
        )

    def test_base_url_rejects_embedded_credentials_and_query(self):
        self.assertEqual(base_url("https://example.test/"), "https://example.test")
        for value in ("file:///tmp/fixture", "http://u:p@localhost", "http://localhost/?token=x"):
            with self.subTest(value=value), self.assertRaises(argparse.ArgumentTypeError):
                base_url(value)

    def test_verify_mode_and_custom_env_path_are_parsed(self):
        parser = parser_for_project()
        args = parser.parse_args(["verify", "--ci"])
        self.assertEqual(args.mode, "ci")
        args = parser.parse_args(["start", "--env-file", "test folder/тест.env", "--build"])
        self.assertEqual(args.env_file.name, "тест.env")
        self.assertTrue(args.build)

    def test_compose_uses_absolute_paths_and_separate_fixture_config(self):
        stack = Stack("test folder/тест.env", "aiets-verify-0123456789ab", fixture=True)
        args = stack.argv("port", "web", "8080")
        self.assertTrue(stack.env_file.is_absolute())
        self.assertIn("aiets-verify-0123456789ab", args)
        self.assertEqual(args[-4].name, "compose.verify.yaml")

    def test_successful_logs_return_numeric_zero(self):
        stack = Stack(__file__)
        with patch.object(stack, "run", return_value="some output") as run:
            self.assertEqual(stack.logs(["web"], 5), 0)
        run.assert_called_once_with("logs", "--no-color", "--tail", "5", "web", timeout=45)

    def test_config_error_does_not_expose_stdout(self):
        stack = Stack(__file__)
        result = type("Result", (), {"stdout": "private value", "returncode": 15})
        with (
            patch("project_runtime.capture", return_value=result),
            self.assertRaises(ProjectError) as raised,
        ):
            stack.config()
        self.assertEqual(raised.exception.code, 15)
        self.assertNotIn("private value", str(raised.exception))

    def test_config_remembers_secrets_for_redaction(self):
        stack = Stack(__file__)
        config = {
            "services": {
                "backend": {
                    "environment": {
                        "POSTGRES_PASSWORD": "fake fixture value",
                        "DJANGO_SECRET_KEY": "T" * 50,
                        "DJANGO_ALLOWED_HOSTS": "localhost",
                    }
                }
            }
        }
        with patch.object(stack, "read", return_value=json.dumps(config)):
            stack.config()
        self.assertIn("fake fixture value", stack.secrets)


if __name__ == "__main__":
    unittest.main()
