# Internship collector

This scheduled job checks [SimplifyJobs](https://github.com/SimplifyJobs/Summer2027-Internships) at 13 and 43 minutes past each hour. It compares active listings with an existing catalog, matches employer identifiers or normalized links, and sends changes in batches. A large drop stops the refresh for inspection.

The receiving Worker must verify the GitHub Actions OIDC identity of this repository and workflow. Set the Actions variable `SYNC_URL` to its HTTPS sync endpoint. The script uses the Python standard library. No Discord credentials or Cloudflare account tokens are needed by the runner.
