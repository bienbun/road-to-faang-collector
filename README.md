# Internship collector

This scheduled job checks [SimplifyJobs](https://github.com/SimplifyJobs/Summer2027-Internships) at 13 and 43 minutes past each hour. It compares active listings with an existing catalog, matches employer identifiers or normalized links, and sends changes in batches. A large drop stops the refresh for inspection.

The receiving Worker must verify the GitHub Actions OIDC identity of this repository and workflow. Set the Actions variable `SYNC_URL` to its HTTPS sync endpoint. The script uses the Python standard library. No Discord credentials or Cloudflare account tokens are needed by the runner.

## Supplementary sources
Four full passes per UTC day (00:13, 06:13, 12:13, 18:13), plus manual dispatch and main pushes. Other runs refresh Simplify. boards.py checks Vansh's Summer repo (rolling 14 days), yt6363's software section, public employer boards, the newest monthly Who is Hiring thread via Algolia and public Direct Consideration issues where accessible. Failed sources log incomplete and retain unmatched prior entries. Missing from discovery is not proof a job closed. Dates on relative-age listings are estimates. Verify eligibility, deadlines and pay with employers. Only the first five supplemental discoveries are eligible for initial notifications.
