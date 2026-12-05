# OpenAds Analytics — বাংলা গাইড

**OpenAds Analytics** একটি ফ্রি, ওপেন-সোর্স এবং প্রাইভেসি-বান্ধব বিজ্ঞাপন অ্যানালিটিক্স টুলকিট। এটি মূলত Meta / Facebook Ads Manager থেকে এক্সপোর্ট করা CSV ও Excel (`.xlsx`) রিপোর্ট আপনার নিজের কম্পিউটারে অফলাইনে বিশ্লেষণ করার জন্য তৈরি।

## মূল সুবিধাসমূহ

- **সম্পূর্ণ প্রাইভেট ও অফলাইন:** আপনার বিজ্ঞাপন খরচ বা ক্লায়েন্টের কোনো ডেটা বাইরের সার্ভারে পাঠানো হয় না।
- **স্বয়ংক্রিয় KPI হিসাব:** CPC, CPM, CTR, CPA, ROAS, Reach, Frequency, Lead Cost (CPL), Cost per Unique Messaging Contact এবং Budget Utilization %।
- **ডুপ্লিকেট ডেটা শনাক্তকরণ:** একাধিক রিপোর্ট মার্জ করার সময় একই সারি দুবার ঢুকে গেলে তা স্বয়ংক্রিয়ভাবে ধরে ফেলে।
- **দৈনিক, সাপ্তাহিক ও মাসিক রিপোর্ট:** Daily, Weekly এবং Monthly ট্রেন্ড বিশ্লেষণ।
- **রিপোর্ট এক্সপোর্ট:** এক ক্লিকেই CSV, Excel (`.xlsx`), PDF এবং Google Sheets API JSON এক্সপোর্ট।
- **পেইড AI API বাধ্যতামূলক নয়:** বিল্ট-ইন রুল ইঞ্জিন সম্পূর্ণ অফলাইনে অ্যালার্ট ও পরামর্শ দেয়।

## দ্রুত শুরু (Quick Start)

### ১. ব্যাকএন্ড ও CLI চালু করা

```bash
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
```

ডেমো ডেটাসেট বিশ্লেষণ করুন:

```bash
openads analyze examples/meta_ads_sample.csv --period weekly --export-pdf report.pdf
```

লোকাল API সার্ভার চালু করুন:

```bash
uvicorn openads_analytics.api:app --host 127.0.0.1 --port 8000
```

### ২. ওয়েব ড্যাশবোর্ড চালু করা

```bash
cd frontend
npm install
npm run dev
```

ব্রাউজারে `http://localhost:5173` ওপেন করুন এবং আপনার Meta Ads CSV বা Excel ফাইল আপলোড করুন।

## অবদান রাখুন (Contributing)

বাগ রিপোর্ট, নতুন ফিচারের প্রস্তাব, অথবা বাংলা/ইংরেজি ডকুমেন্টেশন উন্নত করতে [CONTRIBUTING.md](../../CONTRIBUTING.md) দেখুন।
