import json
import unittest
from unittest import mock

import llm
from web_app import app
from retrieval import kb, retrieve

# question -> text the answer must contain
CASES = {
    "How much is tuition?": "$4,000",
    "What scholarships are available?": "Scholarship",
    "scholarship for IELTS 6.5": "70% scholarship",
    "Tell me about the admission process": "Offer letter",
    "what documents do I need to apply": "Passport",
    "english requirement for bachelor": "IELTS 5.5",
    "dorm rules": "penalty",
    "what time is the dorm curfew": "11:30",
    "how much does the dormitory cost": "$1,100",
    "where can I eat halal food": "halal",
    "can I work part time": "hours",
    "what is the minimum wage": "10,700",
    "grading system GPA": "4.50",
    "who is the president": "John",
    "who is head of AI department": "KHAN, Jebran",
    "how to join cricket club": "zimannan",
    "counselling center": "2109",
    "where is the global campus address": "Bongpo",
    "Describe the campus facilities": "Gym",
    "international office phone number": "639",
    "when is the spring 2027 deadline": "2027",
    "class timetable": "does not have",
    "scolarship": "cholarship",
    "Tell me about KDU": "1981",
    "tuition for masters": "$5,000",
    "dormitory master phone": "639.0126",
}


def offline(*args, **kwargs):
    raise OSError("Ollama is not running")


@mock.patch.object(llm, "embed", offline)
class ChatTests(unittest.TestCase):
    def ask(self, message, history=None):
        reply = app.test_client().post("/api/chat", json={"message": message, "history": history})
        return [json.loads(line) for line in reply.get_data(as_text=True).splitlines()]

    def test_retrieval_finds_the_facts(self):
        for question, expected in CASES.items():
            with self.subTest(question=question):
                query = "glance history" if question == "Tell me about KDU" else question
                self.assertIn(expected, " ".join(s["heading"] + s["body"] for s in retrieve(query)))

    def test_model_gets_context_and_history(self):
        seen = []

        def fake_chat(messages):
            seen.append(messages)
            yield "How much is tuition for masters?" if len(messages) == 1 else "$5,000"

        with mock.patch.object(llm, "chat", fake_chat):
            events = self.ask("and for masters?", [{"role": "user", "content": "How much is tuition?"}])
        self.assertEqual(events[-1], {"text": "$5,000"})
        self.assertIn("$5,000", seen[-1][0]["content"])
        self.assertEqual(seen[-1][-1]["content"], "and for masters?")

    def test_works_without_model(self):
        with mock.patch.object(llm, "chat", offline):
            self.assertIn("$4,000", self.ask("How much is tuition?")[-1]["text"])

    def test_bad_input(self):
        for body in [{}, {"message": 5}, []]:
            self.assertEqual(app.test_client().post("/api/chat", json=body).status_code, 400)


if __name__ == "__main__":
    unittest.main()
