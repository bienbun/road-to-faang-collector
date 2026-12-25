# Internship collector

This scheduled job checks [SimplifyJobs](https://github.com/SimplifyJobs/Summer2027-Internships) at 13 and 43 minutes past each hour. It compares active listings with an existing catalog, matches employer identifiers or normalized links, and sends changes in batches. A large drop stops the refresh for inspection.

The receiving Worker must verify the GitHub Actions OIDC identity of this repository and workflow. Set the Actions variable `SYNC_URL` to its HTTPS sync endpoint. The script uses the Python standard library. No Discord credentials or Cloudflare account tokens are needed by the runner.

## Supplementary sources
Four full passes per UTC day (00:13, 06:13, 12:13, 18:13), plus manual dispatch and main pushes. Other runs refresh Simplify. boards.py checks Vansh's Summer repo (rolling 14 days), yt6363's software section, public employer boards, the newest monthly Who is Hiring thread via Algolia and public Direct Consideration issues where accessible. Failed sources log incomplete and retain unmatched prior entries. Missing from discovery is not proof a job closed. Dates on relative-age listings are estimates. Verify eligibility, deadlines and pay with employers. Only the first five supplemental discoveries are eligible for initial notifications.

## Priority employers
Apple, Google, Amazon, Meta, Microsoft, NVIDIA, AMD and Tesla are watched across the primary feed and supplements. The Vansh lookback extends to the season checkpoint for these employers. Additional inputs include US search results from Apple, Google and Amazon, plus employer links from Emjumaev/FAANG-2027-Internships-Tracker, speedyapply/2027-SWE-College-Jobs and ApplyGuy/2027-Internships. Search pages are samples. No guarantee of complete coverage. Google dates reflect discovery. Matching uses the employer domain and requisition ID so tracking parameters, job title slugs and later primary feed appearances do not create a second alert. Different IDs remain distinct.

## Health reports
The runner submits aggregate source counts and a bounded list of public review links over the existing signed sync. The primary pass updates the active count. Each full pass records parsed rows, matches and distinct retained candidates by source. Partial feeds retain earlier unmatched rows. Greenhouse and Ashby are grouped in Discord. A failed scan and a healthy zero are separate states. Apple, Google and Amazon stop on exhaustion, a repeated page or the ten-page limit. Google uses its internship search level.

Inactive primary matches are checked against supported public Workday endpoints, at most one per host per pass. Failed checks and ambiguous classifications remain in the review list. Review links and unconfirmed terms are not verified Summer openings. The issue reader uses public pages only. A blocked publisher must be reviewed manually.
