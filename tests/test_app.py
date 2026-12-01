import tempfile
import unittest
from pathlib import Path

from app import create_app


class QuickNoteApiTestCase(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test_notes.db"
        self.app = create_app({"TESTING": True, "DATABASE": str(self.db_path)})
        self.client = self.app.test_client()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_index_serves_spa(self):
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn(b"Quick Note", res.data)
        self.assertIn(b"created by Jk", res.data)
        self.assertIn(b"jaganjk1018@gmail.com", res.data)

    def test_create_and_list_notes(self):
        # Initially empty
        res = self.client.get("/api/notes")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["notes"], [])

        # Create a note
        create_res = self.client.post(
            "/api/notes",
            json={"title": "Groceries", "content": "Milk, eggs, bread", "color": "amber"},
        )
        self.assertEqual(create_res.status_code, 201)
        created = create_res.get_json()["note"]
        self.assertEqual(created["title"], "Groceries")
        self.assertEqual(created["content"], "Milk, eggs, bread")
        self.assertEqual(created["color"], "amber")
        self.assertFalse(created["pinned"])

        # Persists on subsequent GET
        list_res = self.client.get("/api/notes")
        self.assertEqual(list_res.status_code, 200)
        notes = list_res.get_json()["notes"]
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["id"], created["id"])

    def test_create_note_rejects_empty_content(self):
        res = self.client.post("/api/notes", json={"title": "Empty", "content": "   "})
        self.assertEqual(res.status_code, 400)
        self.assertIn("error", res.get_json())

    def test_update_and_pin_note(self):
        first = self.client.post("/api/notes", json={"content": "First note"}).get_json()["note"]
        second = self.client.post("/api/notes", json={"content": "Second note"}).get_json()["note"]

        # Pin the first note so it sorts above the second
        patch_res = self.client.patch(
            f"/api/notes/{first['id']}",
            json={"title": "Pinned First", "pinned": True, "color": "sage"},
        )
        self.assertEqual(patch_res.status_code, 200)
        updated = patch_res.get_json()["note"]
        self.assertTrue(updated["pinned"])
        self.assertEqual(updated["title"], "Pinned First")
        self.assertEqual(updated["color"], "sage")

        notes = self.client.get("/api/notes").get_json()["notes"]
        self.assertEqual([n["id"] for n in notes], [first["id"], second["id"]])

    def test_search_notes(self):
        self.client.post("/api/notes", json={"title": "Python", "content": "Flask + SQLite"})
        self.client.post("/api/notes", json={"title": "Weekend", "content": "Go hiking"})

        res = self.client.get("/api/notes?q=Flask")
        self.assertEqual(res.status_code, 200)
        notes = res.get_json()["notes"]
        self.assertEqual(len(notes), 1)
        self.assertEqual(notes[0]["title"], "Python")

    def test_delete_note_and_missing_id(self):
        created = self.client.post("/api/notes", json={"content": "Temp note"}).get_json()["note"]
        note_id = created["id"]

        del_res = self.client.delete(f"/api/notes/{note_id}")
        self.assertEqual(del_res.status_code, 200)
        self.assertEqual(del_res.get_json()["deleted_id"], note_id)

        # Deleting or updating again returns 404
        self.assertEqual(self.client.delete(f"/api/notes/{note_id}").status_code, 404)
        self.assertEqual(self.client.patch(f"/api/notes/{note_id}", json={"pinned": True}).status_code, 404)


if __name__ == "__main__":
    unittest.main()

