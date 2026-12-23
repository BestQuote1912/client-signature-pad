"""Run with: python -m unittest -v   (needs reportlab and python-docx as well as requirements.txt)"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import engine
from rules import FORMS, MISC, RULES

# Made-up documents: what the file is called, what it says, where it belongs.
SAMPLES = [
    ("scan0001.pdf", "NORTHBANK\nYour current account statement\n1 May to 31 May\nSort code 00-00-00 Account number 00000000\nDate Description Paid out Paid in Balance\nOpening balance 1,204.11\nDirect debit council tax 140.00\nSalary ACME LTD 2,310.44", "Bank Stats"),
    ("Document (3).pdf", "ACME LTD\nEmployee: A Sample  Payroll no 14\nTax code 1257L  NI number QQ123456C\nBasic pay 2,900.00\nGross pay 2,900.00\nNet pay 2,310.44\nPaid by BACS sort code 00-00-00 account number 00000000", "Income"),
    ("P60 2025.pdf", "P60 End of Year Certificate\nTax year to 5 April 2025\nEmployer PAYE reference", "Income"),
    ("sa302.pdf", "HM Revenue & Customs\nTax calculation 2024-25\nProfit from self-employment\nTotal income received\nDividends", "Income"),
    ("IMG_2231.txt", "UK DRIVING LICENCE\n1. SAMPLE\n2. ALEX\n3. 01.01.1980 UNITED KINGDOM\n4a. DVLA", "ID"),
    ("photo.txt", "PASSPORT PASSEPORT\nUNITED KINGDOM\nP<GBRSAMPLE<<ALEX<<<<<<<<<<<<<<<<\nNationality BRITISH CITIZEN", "ID"),
    ("letter.pdf", "Mortgage Offer\nWe are pleased to offer you a loan secured on 1 Sample Street.\nThis offer is based on the valuation report. Your solicitor will act.\nYou must have buildings insurance.\nEarly repayment charges apply. APRC 5.1%", "Offer"),
    ("illus.pdf", "Mortgage Illustration\nThis document was produced for A Sample\nThe APRC is 5.2%\nEarly repayment charges\nAmount of each instalment", "KFI Illustrations"),
    ("SampleDIP.pdf", "Decision in Principle\nBased on what you told us we could lend\nThis is not a mortgage offer and is subject to full application", "DIP"),
    ("download.pdf", "Official copy of register of title\nTitle number AB123456\nEdition date 01.02.2020\nHM Land Registry\nCharges register: mortgage to a bank", "Land Registry"),
    ("report.pdf", "Checkmyfile Multi Agency Credit Report\nExperian Equifax TransUnion\nElectoral roll\nBank statement accounts\nMortgage", "Credit Reports"),
    ("cert.pdf", "Energy performance certificate (EPC)\n1 Sample Street\nEnergy rating C\nTotal floor area 80 square metres", "Property EPC Valuations PP"),
    ("cert2.pdf", "Electrical Installation Condition Report\nBS 7671\nConsumer unit observations", "Electrical Reports"),
    ("Block A.pdf", "Form EWS1: External Wall Fire Review\nCladding combustible", "Fire Reports"),
    ("agents letter.pdf", "Sample & Co Estate Agents\nMEMORANDUM OF SALE\nVendor: B Example  Purchaser: A Sample\nVendor's solicitor: Example LLP\nAgreed price 250,000 subject to contract", "MOS Sale Particulars"),
    ("gift.pdf", "Gifted Deposit Letter\nI confirm the gift of 20,000 is non-repayable and I will have no interest in the property", "Deposit"),
    ("policy.pdf", "Your Home Insurance\nPolicy schedule\nBuildings cover sum insured 500,000\nExcess 250", "Buildings Insurance"),
    ("policy2.pdf", "Life Insurance with Critical Illness\nLife assured A Sample\nSum assured 200,000", "Life Insurance"),
    ("dwp.pdf", "Department for Work and Pensions\nAbout your State Pension\nWeekly amount", "Pension income"),
    ("care.pdf", "Example LLP Solicitors\nClient care letter\nYour conveyancing purchase. Our fees are 900 plus VAT", "Sols"),
    ("quote.pdf", "Conveyancing Quote\nLegal fees 900 plus VAT\nDisbursements\nTotal fees", "Quotes"),
    ("Factfind Sample.docx", "Confidential Fact Find\nApplicant 1  Applicant 2\nMarital status\nNumber of dependants\nBank statement attached? Income", "Factfind"),
    ("afford.pdf", "Affordability calculator results\nMaximum loan 240,000\nLoan to income 4.5", "Aff Calc"),
    ("plot.pdf", "Reservation Form\nDeveloper: Sample Homes\nPlot number 14\nReservation fee 500\nNHBC", "Developer"),
    ("dec.pdf", "Mortgage application declaration\nI/we declare that the information is true\nSignature of applicant", "FMA Lender Decs"),
    ("suit.pdf", "Suitability Letter\nWe recommend the following mortgage. Our fee is 495.\nThe lender's mortgage offer will follow", "Compliance"),
    ("reqs.pdf", "Outstanding requirements\nThe underwriter has reviewed the case. Please provide:\n- 3 months bank statements\n- latest payslip", "Lender Requirements"),
    ("Debt Report.xlsx", "Creditor Total outstanding Monthly payment\nTotal debt", "Debt Calculator"),
    ("pmi.pdf", "Private Medical Insurance\nMembership number\nOutpatient cover", "PMI"),
    # These must not be guessed at.
    ("holiday.txt", "Thanks for a lovely lunch. See you in the new year.", MISC),
    ("scan.pdf", "", MISC),
    ("card.pdf", "Your credit card statement\nMinimum payment 25.00\nCredit limit 4,000\nAccount number 0000\nPaid in\nDirect debit\nBrought forward", MISC),
    ("gas.pdf", "Landlord Gas Safety Record\nAppliance details\nBoiler flue", MISC),
]


class Scoring(unittest.TestCase):
    def test_samples(self):
        for name, text, want in SAMPLES:
            with self.subTest(name=name, want=want):
                got, why = engine.classify(name, text)
                self.assertEqual(got, want, why)

    def test_folder_name_alone(self):
        for folder in RULES:
            with self.subTest(folder=folder):
                self.assertEqual(engine.classify(folder + ".pdf", "")[0], folder)

    def test_filenames(self):
        for name, want in [("Jan bank statement.pdf", "Bank Stats"), ("AlexPassport.jpg", "ID"), ("sols quote.pdf", MISC),
                           ("life insurance quote.pdf", "Life Insurance"), ("mortgage_offer_v2.pdf", "Offer"),
                           ("pension statement.pdf", "Pension income"), ("video.mp4", MISC), ("Invalid.pdf", MISC)]:
            with self.subTest(name=name):
                self.assertEqual(engine.classify(name, "")[0], want)

    def test_own_words_and_extra_folders(self):
        self.assertEqual(engine.classify("gas.pdf", "Landlord Gas Safety Record", own_words={"Property EPC Valuations PP": ["gas safety"]})[0],
                         "Property EPC Valuations PP")
        self.assertEqual(engine.classify("Gas Certs june.pdf", "", folders=["Gas Certs"])[0], "Gas Certs")


class Filing(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.clients = self.tmp / "Clients"
        for c in ("New Client Folder", "Sample, Alex", "Example, Bo"):
            for f in [*RULES, MISC]:
                (self.clients / c / f).mkdir(parents=True)
        (self.clients / "Newsletters").mkdir()
        self.alex = self.clients / "Sample, Alex"
        self.store = engine.Store(self.tmp / "data")
        self.filer = engine.Filer(self.store)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def put(self, folder, name, text="Mortgage Offer. We are pleased to offer"):
        p = Path(folder) / name
        p.write_text(text, "utf-8")
        return p

    def settle(self):
        self.filer.scan()
        return self.filer.scan()

    def test_new_file_is_filed_and_old_ones_stay(self):
        old = self.put(self.alex, "old offer.txt")
        self.assertEqual(self.filer.start_watching(self.clients, False), (2, 1))
        self.put(self.alex, "new.txt")
        self.assertEqual(self.filer.scan(), [])                   # first look only notes it
        self.assertEqual(len(self.filer.scan()), 1)
        self.assertTrue((self.alex / "Offer" / "new.txt").exists())
        self.assertTrue(old.exists())

    def test_arrivals_while_closed_are_filed_on_restart(self):
        self.filer.start_watching(self.clients, False)
        self.put(self.alex, "new.txt")
        self.filer = engine.Filer(engine.Store(self.tmp / "data"))
        self.assertEqual(len(self.settle()), 1)

    def test_never_overwrites(self):
        self.filer.start_watching(self.clients, False)
        self.put(self.alex / "Offer", "a.txt", "keep me")
        self.put(self.alex, "a.txt")
        self.settle()
        self.assertEqual((self.alex / "Offer" / "a.txt").read_text(), "keep me")
        self.assertTrue((self.alex / "Offer" / "a (2).txt").exists())

    def test_template_standard_files_and_other_folders_untouched(self):
        self.filer.start_watching(self.clients, False)
        stay = [self.put(self.clients / "New Client Folder", "offer.txt"), self.put(self.clients, "offer.txt"),
                self.put(self.clients / "Newsletters", "offer.txt"), self.put(self.alex, "Broker File Update.pdf"),
                self.put(self.alex, "~$offer.docx"), self.put(self.alex, "offer.pdf.crdownload"), self.put(self.alex / "Sols", "offer.txt")]
        self.assertEqual(self.settle(), [])
        self.assertTrue(all(p.exists() for p in stay))

    def test_growing_file_waits(self):
        self.filer.start_watching(self.clients, False)
        p = self.put(self.alex, "a.txt", "part")
        self.filer.scan()
        self.put(self.alex, "a.txt", "Mortgage Offer. We are pleased to offer, and more")
        self.assertEqual(self.filer.scan(), [])
        self.assertTrue(p.exists())

    def test_new_and_renamed_clients(self):
        self.put(self.alex, "old offer.txt")
        self.filer.start_watching(self.clients, False)
        self.alex.rename(self.clients / "Sample, Alex - completed")
        shutil.copytree(self.clients / "New Client Folder", self.clients / "Third, Cy")
        self.put(self.clients / "Third, Cy", "passport.txt", "")
        moved = self.settle()
        self.assertEqual([m["folder"] for m in moved], ["ID"])

    def test_undo_sticks_and_refile(self):
        self.filer.start_watching(self.clients, False)
        p = self.put(self.alex, "new.txt")
        entry = self.settle()[0]
        self.filer.undo(entry)
        self.assertTrue(p.exists())
        self.assertEqual(self.settle(), [])
        self.filer.refile(entry, "DIP")
        self.assertTrue((self.alex / "DIP" / "new.txt").exists())

    def test_wrong_folder_is_refused(self):
        with self.assertRaises(ValueError):
            self.filer.start_watching(self.clients / "Newsletters", False)

    def test_new_client(self):
        template = self.clients / "New Client Folder"
        self.put(template, "offer checklist.txt")
        self.put(template / "Sols", "Client Referral Form.pdf")
        self.filer.start_watching(self.clients, False)
        made = Path(self.filer.new_client("  Third,  Cy. ")[0])
        self.assertEqual(made, self.clients / "Third, Cy")
        self.assertEqual(sorted(p.relative_to(made) for p in made.rglob("*")), sorted(p.relative_to(template) for p in template.rglob("*")))
        self.assertEqual(self.settle(), [])                       # the template's own files stay put
        self.put(made, "passport.txt", "")
        self.assertEqual([m["folder"] for m in self.settle()], ["ID"])
        self.assertTrue((template / "offer checklist.txt").exists())

    def form(self, path, values):
        from reportlab.pdfgen import canvas
        c = canvas.Canvas(str(path))
        c.drawString(40, 800, "Form")
        for i, (field, text) in enumerate(values.items()):
            c.acroForm.textfield(name=field, value=text, x=40, y=760 - i * 30, width=150, height=22)
        c.save()

    def test_new_client_forms(self):
        import pypdf
        template = self.clients / "New Client Folder"
        self.form(template / "BestQuote Group Invoice.pdf", {**{f: "PREVIOUS CLIENT" for f in FORMS["Invoice"]}, "Text9": "0"})
        self.form(template / "Broker File Update.pdf", {"Text1": "", "Text2": "", "Text3": ""})
        self.filer.start_watching(self.clients, False)
        made, failed = self.filer.new_client("Third, Cy")
        self.assertEqual(failed, [])
        invoice, update = Path(made) / "Third, Cy - Invoice.pdf", Path(made) / "Third, Cy - Broker File Update.pdf"
        got = pypdf.PdfReader(invoice).get_form_text_fields()
        self.assertEqual((got["Text2"], got["Text11"], got["Text1"], got["Text9"]), ("Ref Third, Cy", "Third, Cy", "", "0"))
        self.assertEqual(pypdf.PdfReader(update).get_form_text_fields()["Text2"], "Third, Cy")
        for obj in pypdf.PdfWriter(clone_from=invoice)._objects:              # nothing left behind out of sight
            self.assertNotIn("PREVIOUS", str(obj))
            if hasattr(obj, "get_data"):
                self.assertNotIn(b"PREVIOUS", obj.get_data())
        os.utime(invoice, (1, 1))                                             # filled in later: still stays put
        self.assertEqual(self.settle(), [])
        self.assertTrue((template / "BestQuote Group Invoice.pdf").exists())

    def test_accents_in_forms(self):
        self.assertEqual(engine.form_text("Živančević-Renée"), "Živancevic-Renée")

    def test_new_client_with_a_changed_form(self):
        self.form(self.clients / "New Client Folder" / "BestQuote Group Invoice.pdf", {"Other": "x"})
        self.filer.start_watching(self.clients, False)
        self.assertEqual(self.filer.new_client("Third, Cy")[1], ["Third, Cy - Invoice.pdf"])

    def test_editing_a_loose_file_leaves_it_there(self):
        old = self.put(self.alex, "notes.txt", "offer")
        self.filer.start_watching(self.clients, False)
        self.put(self.alex, "notes.txt", "Mortgage Offer, now longer")
        self.assertEqual(self.settle(), [])
        old.unlink()
        for _ in range(3):
            self.filer.scan()
        self.put(self.alex, "notes.txt")
        self.assertEqual(len(self.settle()), 1)

    def test_new_client_refusals(self):
        with self.assertRaises(ValueError):
            self.filer.new_client("Third, Cy")                    # no Clients folder chosen yet
        self.filer.start_watching(self.clients, False)
        keep = self.put(self.alex / "ID", "a.txt")
        with self.assertRaises(FileExistsError):
            self.filer.new_client("Sample, Alex")
        self.assertTrue(keep.exists())
        for bad in ("", " . ", "A/B", "A\\B", "..", "What?", "New Client Folder", "nul", "x" * 90):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.filer.new_client(bad)

    def test_new_client_without_a_template(self):
        self.filer.start_watching(self.clients, False)
        shutil.rmtree(self.clients / "New Client Folder")
        made = self.filer.new_client("Third, Cy")[0]
        self.assertEqual(set(engine.subfolders(made)), {*RULES, MISC})

    def test_single_client(self):
        self.filer.start_watching(self.alex, True)
        self.put(self.alex, "x.txt", "zzz")
        self.assertEqual(self.settle()[0]["folder"], MISC)

    @unittest.skipUnless(sys.platform == "win32", "Windows only")
    def test_open_file_waits_until_closed(self):
        self.filer.start_watching(self.clients, False)
        p = self.put(self.alex, "new.txt")
        with open(p):
            self.assertEqual(self.settle(), [])
        self.assertEqual(len(self.filer.scan()), 1)


class Reading(unittest.TestCase):
    """Real files, including a scan with no text in it and a sideways photo."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def picture(self, text):
        from PIL import Image, ImageDraw, ImageFont
        img = Image.new("RGB", (1650, 1000), "white")
        font = next((ImageFont.truetype(f, 42) for f in ("arial.ttf", "DejaVuSans.ttf") if self._has(f)), None)
        ImageDraw.Draw(img).multiline_text((80, 80), text, fill="black", font=font, spacing=18)
        return img

    @staticmethod
    def _has(font):
        from PIL import ImageFont
        try:
            return bool(ImageFont.truetype(font, 10))
        except OSError:
            return False

    def check(self, path, want):
        text, note = engine.read_document(path)
        self.assertEqual(engine.classify("scan001" + path.suffix, text)[0], want, (note, text))

    def test_pdf_and_locked_pdf(self):
        from reportlab.lib.pdfencrypt import StandardEncryption
        from reportlab.pdfgen import canvas
        for name, lock in (("a.pdf", None), ("b.pdf", StandardEncryption("secret"))):
            c = canvas.Canvas(str(self.tmp / name), encrypt=lock)
            for i, line in enumerate(SAMPLES[0][1].splitlines()):
                c.drawString(72, 760 - i * 16, line)
            c.save()
        self.check(self.tmp / "a.pdf", "Bank Stats")
        self.assertEqual(engine.read_document(self.tmp / "b.pdf"), ("", "password protected"))

    def test_word_and_excel(self):
        import docx
        import openpyxl
        d = docx.Document()
        d.add_paragraph("Confidential Fact Find")
        d.save(self.tmp / "a.docx")
        self.check(self.tmp / "a.docx", "Factfind")
        w = openpyxl.Workbook()
        w.active.append(["Debt report", "Creditor"])
        w.save(self.tmp / "a.xlsx")
        self.check(self.tmp / "a.xlsx", "Debt Calculator")

    def test_scanned_pdf(self):
        self.picture(SAMPLES[1][1]).save(self.tmp / "a.pdf")
        self.check(self.tmp / "a.pdf", "Income")

    def test_photos(self):
        img = self.picture(SAMPLES[9][1])
        img.save(self.tmp / "a.jpg")
        self.check(self.tmp / "a.jpg", "Land Registry")
        img.rotate(90, expand=True).save(self.tmp / "b.png")
        self.check(self.tmp / "b.png", "Land Registry")
        import pillow_heif
        pillow_heif.register_heif_opener()
        img.save(self.tmp / "c.heic")
        self.check(self.tmp / "c.heic", "Land Registry")

    def test_damaged(self):
        for ext in (".pdf", ".docx", ".jpg", ".heic"):
            p = self.tmp / ("bad" + ext)
            p.write_bytes(b"not really")
            text, note = engine.read_document(p)
            self.assertEqual(text, "")
            self.assertTrue(note)


if __name__ == "__main__":
    unittest.main()
