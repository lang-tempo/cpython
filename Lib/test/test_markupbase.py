import unittest
from _markupbase import ParserBase

class MockParser(ParserBase):
    def __init__(self):
        super().__init__()
        self.rawdata = ""
        self.reset()
        self.decls = []
        self.comments = []

    def handle_decl(self, decl):
        self.decls.append(decl)

    def unknown_decl(self, data):
        self.decls.append(data)

    def handle_comment(self, data):
        self.comments.append(data)

class TestMarkupBase(unittest.TestCase):
    def test_init_fail(self):
        with self.assertRaisesRegex(RuntimeError, "_markupbase.ParserBase must be subclassed"):
            ParserBase()

    def test_updatepos(self):
        parser = MockParser()
        parser.rawdata = "abc\ndef\nghi"
        parser.updatepos(0, 4)
        self.assertEqual(parser.getpos(), (2, 0))
        parser.updatepos(4, 6)
        self.assertEqual(parser.getpos(), (2, 2))
        parser.updatepos(6, 8)
        self.assertEqual(parser.getpos(), (3, 0))

        # No-op if i >= j
        pos = parser.getpos()
        parser.updatepos(8, 8)
        self.assertEqual(parser.getpos(), pos)
        parser.updatepos(9, 8)
        self.assertEqual(parser.getpos(), pos)

    def test_parse_comment(self):
        parser = MockParser()
        parser.rawdata = "<!--comment-->"
        n = parser.parse_comment(0)
        self.assertEqual(n, len(parser.rawdata))
        self.assertEqual(parser.comments, ["comment"])

        # No report
        parser = MockParser()
        parser.rawdata = "<!--comment-->"
        n = parser.parse_comment(0, report=0)
        self.assertEqual(n, len(parser.rawdata))
        self.assertEqual(parser.comments, [])

        # Incomplete
        parser = MockParser()
        parser.rawdata = "<!--comment"
        n = parser.parse_comment(0)
        self.assertEqual(n, -1)

        # Unexpected call
        parser = MockParser()
        parser.rawdata = "NOT A COMMENT"
        with self.assertRaises(AssertionError):
            parser.parse_comment(0)

    def test_parse_declaration(self):
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE html>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))
        self.assertEqual(parser.decls, ["DOCTYPE html"])

        # Empty comment <!>
        parser = MockParser()
        parser.rawdata = "<!>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, 3)

        # Incomplete
        parser = MockParser()
        parser.rawdata = "<!-"
        n = parser.parse_declaration(0)
        self.assertEqual(n, -1)

        parser = MockParser()
        parser.rawdata = "<!"
        n = parser.parse_declaration(0)
        self.assertEqual(n, -1)

        # Unexpected call
        parser = MockParser()
        parser.rawdata = "NOT A DECL"
        with self.assertRaises(AssertionError):
            parser.parse_declaration(0)

    def test_parse_marked_section(self):
        parser = MockParser()
        parser.rawdata = "<![CDATA[content]]>"
        n = parser.parse_marked_section(0)
        self.assertEqual(n, len(parser.rawdata))
        self.assertEqual(parser.decls, ["CDATA[content"])

        # MS Office extension
        parser = MockParser()
        parser.rawdata = "<![if word]>content<![endif]>"
        n = parser.parse_marked_section(0)
        self.assertEqual(n, len("<![if word]>"))
        self.assertEqual(parser.decls, ["if word"])

        # Incomplete
        parser = MockParser()
        parser.rawdata = "<![CDATA[content"
        n = parser.parse_marked_section(0)
        self.assertEqual(n, -1)

        # Unexpected call
        parser = MockParser()
        parser.rawdata = "<!NOT MARKED"
        with self.assertRaises(AssertionError):
            parser.parse_marked_section(0)

        # Unknown keyword
        parser = MockParser()
        parser.rawdata = "<![UNKNOWN keyword]]>"
        with self.assertRaises(AssertionError):
            parser.parse_marked_section(0)

    def test_doctype_subset(self):
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE html [ <!ELEMENT foo ANY> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))
        self.assertEqual(parser.decls, ["DOCTYPE html [ <!ELEMENT foo ANY> ]"])

        # Complex subset
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE doc [ <!ENTITY e 'v'> <!ATTLIST a attr CDATA #REQUIRED> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

        # Subset with comments
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE doc [ <!-- comment --> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

        # Subset with percentage (parameter entity)
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE doc [ %name; ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

    def test_scan_name_errors(self):
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE " # incomplete name
        n = parser.parse_declaration(0)
        self.assertEqual(n, -1)

        parser.rawdata = "<! " # not a name
        with self.assertRaises(AssertionError):
            parser.parse_declaration(0)

    def test_parse_doctype_element(self):
        parser = MockParser()
        parser.rawdata = "<!ELEMENT name ANY>"
        n = parser.parse_declaration(0)
        self.assertEqual(parser.decls, ["ELEMENT name ANY"])

    def test_parse_doctype_attlist(self):
        parser = MockParser()
        # Simplified attlist: name type [value] [#constraint]
        parser.rawdata = "<!DOCTYPE doc [ <!ATTLIST el attr CDATA #IMPLIED> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

        # Enumerated type
        parser.rawdata = "<!DOCTYPE doc [ <!ATTLIST el attr (a|b) 'a'> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

    def test_parse_doctype_notation(self):
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE doc [ <!NOTATION n SYSTEM 's'> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

    def test_parse_doctype_entity(self):
        parser = MockParser()
        parser.rawdata = "<!DOCTYPE doc [ <!ENTITY % name 'v'> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

        parser.rawdata = "<!DOCTYPE doc [ <!ENTITY name 'v'> ]>"
        n = parser.parse_declaration(0)
        self.assertEqual(n, len(parser.rawdata))

    def test_errors_in_subset(self):
        parser = MockParser()
        # Unexpected char in subset
        parser.rawdata = "<!DOCTYPE doc [ ? ]>"
        with self.assertRaises(AssertionError):
            parser.parse_declaration(0)

        # Unknown declaration in subset
        parser.rawdata = "<!DOCTYPE doc [ <!UNKNOWN> ]>"
        with self.assertRaises(AssertionError):
            parser.parse_declaration(0)

        # Unexpected char after subset
        parser.rawdata = "<!DOCTYPE doc [ ] ? >"
        with self.assertRaises(AssertionError):
            parser.parse_declaration(0)

if __name__ == "__main__":
    unittest.main()
