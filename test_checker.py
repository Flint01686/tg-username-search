import unittest

import checker


class VerdictTests(unittest.TestCase):
    def test_client_labels(self) -> None:
        self.assertEqual(checker.verdict("Username is available"), "free")
        self.assertEqual(checker.verdict("Username is already taken"), "taken")
        self.assertEqual(checker.verdict("Username is invalid"), "reserved")
        self.assertEqual(checker.verdict("Available for purchase"), "sale")
        self.assertEqual(checker.verdict("Username is unavailable"), "taken")
        self.assertEqual(checker.verdict("Username (optional)"), "unknown")

    def test_russian_labels(self) -> None:
        self.assertEqual(checker.verdict("Имя пользователя уже занято"), "taken")
        self.assertEqual(checker.verdict("Некорректное имя пользователя"), "reserved")
        self.assertEqual(checker.verdict("Имя пользователя доступно"), "free")

    def test_webk_label(self) -> None:
        self.assertEqual(checker.webk_label("Telegram WebK 2.3 (687)"), "2.3 (687)")
        self.assertEqual(checker.WEBK_VERSION, "2.3 (687)")
        self.assertIsNone(checker.webk_label("Telegram Desktop 5.0"))

    def test_name_shape(self) -> None:
        self.assertEqual(checker.normalize(" @Storm "), "storm")
        self.assertIsNone(checker.local_issue("storm"))
        self.assertIsNotNone(checker.local_issue("stor"))
        self.assertIsNotNone(checker.local_issue("1storm"))
        self.assertIsNotNone(checker.local_issue("sto__m"))


if __name__ == "__main__":
    unittest.main()
