"""Built-in filing rules, one entry per subfolder of the New Client Folder template.

strong  phrases that name the document. Worth most in the filename or near the top of page 1.
hint    supporting words. Four together are enough on their own; one or two are not.
name    only looked for in the filename (short words that turn up everywhere in text).
unless  if any of these appear, the folder is ruled out.
"""

MISC = "Misc"

RULES = {
    "Aff Calc": {
        "strong": ["affordability calculator", "affordability calculation", "affordability result", "affordability results",
                   "affordability assessment", "borrowing calculator", "affordability illustration"],
        "hint": ["maximum loan", "maximum borrowing", "you could borrow", "loan to income", "monthly commitments", "affordability"],
        "name": ["aff calc", "affordability", "aff"]},
    "Bank Stats": {
        "strong": ["bank statement", "bank statements", "current account statement", "statement of account", "account statement"],
        "hint": ["sort code", "account number", "paid in", "paid out", "money in", "money out", "opening balance",
                 "closing balance", "balance brought forward", "brought forward", "direct debit", "standing order",
                 "card payment", "iban", "bic", "arranged overdraft", "withdrawn", "start balance", "end balance"],
        "name": ["bank stat", "bank stats", "bank st", "bs"],
        "unless": ["credit card statement", "minimum payment", "mortgage statement", "redemption statement", "payslip", "pay slip"]},
    "Buildings Insurance": {
        "strong": ["buildings insurance", "building insurance", "home insurance", "buildings and contents", "household insurance",
                   "landlord insurance", "property insurance schedule", "block insurance"],
        "hint": ["sum insured", "rebuild cost", "policy schedule", "certificate of insurance", "excess", "contents cover", "buildings cover"],
        "name": ["b and c", "buildings ins", "home ins"]},
    "Compliance": {
        "strong": ["suitability letter", "suitability report", "terms of business", "privacy notice", "client agreement",
                   "initial disclosure document", "letter of recommendation", "mortgage recommendation", "recommendation letter",
                   "reasons why letter", "demands and needs", "fee agreement", "data protection consent", "vulnerable client"],
        "hint": ["financial conduct authority", "our recommendation", "we recommend", "our fee", "complaints", "data protection"],
        "name": ["compliance", "suitability", "idd", "tob", "gdpr", "recommendation"]},
    "Credit Reports": {
        "strong": ["credit report", "credit file", "checkmyfile", "check my file", "clearscore", "multi agency credit report",
                   "statutory credit report", "credit score report"],
        "hint": ["experian", "equifax", "transunion", "credit score", "electoral roll", "payment history", "hard search", "searches", "defaults"],
        "name": ["experian", "equifax", "transunion", "credit score", "cmf"]},
    "Debt Calculator": {
        "strong": ["debt report", "debt calculator", "debt consolidation", "debts to consolidate", "debt schedule", "debt summary"],
        "hint": ["total debt", "creditor", "outstanding balance", "monthly payment", "total outstanding", "to be repaid"],
        "name": ["debt", "debts"]},
    "Deposit": {
        "strong": ["gifted deposit", "gift letter", "deposit gift", "proof of deposit", "source of deposit", "source of funds",
                   "proof of funds", "gift declaration", "lifetime isa", "help to buy isa"],
        "hint": ["gift", "donor", "non repayable", "not repayable", "savings", "no interest in the property"],
        "name": ["deposit", "gift", "savings", "pof"]},
    "Developer": {
        "strong": ["reservation form", "reservation agreement", "uk finance disclosure form", "cml disclosure form",
                   "developer incentives", "plot reservation", "disclosure of incentives"],
        "hint": ["new build", "plot number", "plot", "nhbc", "developer", "reservation fee", "site name", "build completion"],
        "name": ["developer", "reservation", "nhbc", "plot", "new build"]},
    "DIP": {
        "strong": ["decision in principle", "agreement in principle", "mortgage in principle", "mortgage promise",
                   "lending decision in principle", "dip certificate", "aip certificate"],
        "hint": ["in principle", "subject to full application", "not a mortgage offer", "decision reference", "accepted in principle"],
        "name": ["dip", "aip", "mip"]},
    "Electrical Reports": {
        "strong": ["electrical installation condition report", "eicr", "electrical installation certificate",
                   "minor electrical installation works", "electrical safety certificate", "periodic inspection report",
                   "electrical report", "portable appliance testing"],
        "hint": ["bs 7671", "consumer unit", "circuit", "niceic", "napit", "electrician", "observations"],
        "name": ["electrical", "electric cert"]},
    "Estate Agents": {
        "strong": ["estate agent details", "estate agents details", "estate agency agreement", "offer accepted letter",
                   "proof of offer accepted"],
        "hint": ["estate agents", "estate agent", "sales negotiator", "viewing", "offer accepted", "vendor"],
        "name": ["estate agent", "estate agents", "ea details"]},
    "Factfind": {
        "strong": ["fact find", "factfind", "client questionnaire", "mortgage questionnaire", "confidential client review"],
        "hint": ["number of dependants", "marital status", "employment status", "existing commitments", "monthly expenditure",
                 "applicant 1", "applicant 2", "attitude to risk"],
        "name": ["fact find", "factfind", "ff"]},
    "Fire Reports": {
        "strong": ["fire risk assessment", "ews1", "external wall fire review", "external wall system", "fire safety report",
                   "fire safety certificate", "fire report", "fire detection and alarm"],
        "hint": ["means of escape", "fire doors", "cladding", "combustible", "responsible person", "bs 5839", "evacuation"],
        "name": ["fire", "fra", "ews"]},
    "FMA Lender Decs": {
        "strong": ["full mortgage application", "mortgage application form", "lender declaration", "lenders declaration",
                   "applicant declaration", "applicants declaration", "mortgage declaration", "application declaration",
                   "mortgage application declaration", "mortgage application summary", "application submitted"],
        "hint": ["i we declare", "i we confirm", "i we authorise", "declaration", "signature of applicant", "application number"],
        "name": ["fma", "dec", "decs", "declaration", "application form"]},
    "ID": {
        "strong": ["driving licence", "driving license", "council tax bill", "proof of identity", "proof of address",
                   "biometric residence permit", "residence permit", "utility bill", "birth certificate", "marriage certificate",
                   "electronic identity check", "deed poll", "united kingdom of great britain and northern ireland passport"],
        "hint": ["passport", "passeport", "nationality", "date of birth", "place of birth", "dvla", "date of expiry",
                 "british citizen", "council tax", "electricity charges", "gas charges", "kwh", "surname"],
        "name": ["id", "passport", "licence", "license", "poa", "council tax", "utility", "visa", "brp"]},
    "Income": {
        "strong": ["payslip", "pay slip", "pay advice", "payslips", "p60 end of year certificate", "end of year certificate", "sa302",
                   "tax calculation", "tax year overview", "contract of employment", "employment contract", "employers reference",
                   "proof of income", "accountants certificate", "self assessment tax return", "unaudited financial statements",
                   "statement of earnings", "award notice", "universal credit statement"],
        "hint": ["net pay", "gross pay", "tax code", "national insurance", "ni number", "paye", "employee", "employer", "basic pay",
                 "taxable pay", "year to date", "salary", "profit and loss", "hm revenue", "deductions", "payroll"],
        "name": ["p60", "p45", "p11d", "sa302", "tyo", "payslip", "wage slip", "wages", "accounts", "income", "salary"]},
    "KFI Illustrations": {
        "strong": ["mortgage illustration", "key facts illustration", "european standardised information sheet", "esis",
                   "keyfacts about this mortgage", "personalised illustration"],
        "hint": ["aprc", "overall cost for comparison", "illustration", "early repayment charge", "early repayment charges",
                 "amount of each instalment", "borrowing rate", "number of payments"],
        "name": ["kfi", "esis", "illustration", "illus"]},
    "Land Registry": {
        "strong": ["official copy of register of title", "official copy of title plan", "register of title", "title register",
                   "title plan", "hm land registry", "land registry"],
        "hint": ["title number", "title absolute", "proprietorship register", "charges register", "property register", "edition date"],
        "name": ["title", "land reg", "lr", "tr1"]},
    "Lender Requirements": {
        "strong": ["outstanding requirements", "lender requirements", "further information required", "additional information required",
                   "documents required", "packaging requirements", "packaging guide", "underwriter requirements", "case requirements"],
        "hint": ["underwriter", "please provide", "we require", "outstanding", "requirement", "please upload", "in order to proceed"],
        "name": ["requirements", "reqs", "packaging"]},
    "Life Insurance": {
        "strong": ["life insurance", "life assurance", "critical illness", "term assurance", "income protection", "life cover",
                   "relevant life", "whole of life", "family income benefit"],
        "hint": ["life assured", "sum assured", "beneficiary", "in trust", "policy term", "underwriting decision", "decreasing", "premium"],
        "name": ["life", "cic", "protection", "life ins"]},
    "MOS Sale Particulars": {
        "strong": ["memorandum of sale", "sales memorandum", "memorandum of agreed sale", "notification of sale", "sale particulars",
                   "sales particulars", "confirmation of sale", "property particulars"],
        "hint": ["vendors solicitor", "purchasers solicitor", "sellers solicitor", "buyers solicitor", "agreed price", "agreed sale price",
                 "subject to contract", "purchaser", "vendor", "council tax band", "guide price"],
        "name": ["mos", "memo of sale", "particulars", "brochure"]},
    "Offer": {
        "strong": ["mortgage offer", "offer of loan", "offer of mortgage", "mortgage loan offer", "formal offer", "offer of advance",
                   "offer document", "binding offer"],
        "hint": ["offer valid until", "offer expires", "offer expiry", "special conditions", "we are pleased to offer",
                 "conditions of this offer", "reflection period", "this offer"],
        "name": ["offer", "mortgage offer"],
        "unless": ["memorandum of sale", "sales memorandum"]},
    "Pension income": {
        "strong": ["state pension", "pension statement", "pension payslip", "pension income", "annuity statement", "annual pension",
                   "pension forecast", "pension advice slip", "pension award", "pension credit"],
        "hint": ["pension", "annuity", "drawdown", "department for work and pensions", "pensioner", "pension scheme", "lump sum"],
        "name": ["pension", "annuity"]},
    "PMI": {
        "strong": ["private medical insurance", "private health insurance", "health insurance", "medical insurance", "bupa",
                   "axa health", "vitalityhealth", "vitality health"],
        "hint": ["outpatient", "inpatient", "moratorium", "hospital list", "medical history", "membership number"],
        "name": ["pmi"]},
    "Property EPC Valuations PP": {
        "strong": ["energy performance certificate", "valuation report", "mortgage valuation", "homebuyer report", "home survey",
                   "building survey", "planning permission", "grant of planning", "structural survey", "structural report",
                   "desktop valuation", "valuation for mortgage purposes", "building regulations completion certificate",
                   "rental valuation", "homebuyers report"],
        "hint": ["energy rating", "energy efficiency rating", "market value", "rics", "surveyor", "planning authority",
                 "comparable", "reinstatement", "floor area", "construction", "condition rating", "planning application"],
        "name": ["epc", "valuation", "val", "survey", "planning", "avm"]},
    "Quotes": {
        "strong": ["conveyancing quote", "conveyancing quotation", "quote reference", "quotation reference", "legal fees quote",
                   "your quotation"],
        "hint": ["quote", "quotation", "estimate", "total fees", "plus vat", "disbursements", "valid for"],
        "name": ["quote", "quotes", "quotation", "estimate"]},
    "Sols": {
        "strong": ["client care letter", "property information form", "fittings and contents form", "contract for sale", "draft contract",
                   "report on title", "client referral form", "solicitors details", "solicitor details", "certificate of title",
                   "exchange of contracts", "completion statement", "search report", "transfer of whole of registered title"],
        "hint": ["solicitor", "solicitors", "conveyancer", "conveyancing", "sra", "licensed conveyancers", "completion date", "enquiries"],
        "name": ["sols", "solicitor", "solicitors", "conveyancing", "conveyancer", "ta6", "ta10", "ta7", "searches"]},
    "Submission Folder": {
        "strong": ["case submission", "submission checklist", "submission summary", "submission sheet"],
        "hint": ["submission", "submitted"],
        "name": ["submission"]},
}

# Standard files that sit loose in every new client folder and must stay there,
# with what each is called once it carries the client's name: "Jane Smith - Invoice.pdf".
STANDARD = {"BestQuote Group Invoice.pdf": "Invoice", "Broker File Update.pdf": "Broker File Update"}
LEAVE_ALONE = list(STANDARD)

# What to type into the boxes of each standard form for a new client. {name} is the client.
# The invoice template was made from a finished invoice, so its boxes are also emptied:
# otherwise one client's details would be copied into every other client's folder.
FORMS = {
    "Invoice": {"Text1": "", "Text2": "Ref {name}", "Text3": "", "Text4": "Our Ref ", "Text6": "", "Text8": "", "Text10": "",
                "Text11": "{name}", "Text12": "", "Text13": "", "Text14": ""},
    "Broker File Update": {"Text2": "{name}"},           # the Client Reference box
}
