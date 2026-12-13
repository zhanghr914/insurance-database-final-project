# Publish the prepared repository when a GitHub account is available

GitHub publication remains outstanding because the user reported no account connection or target repository. Local implementation, evidence and report are complete. No GitHub URL has been invented, and the archive has not been submitted to Brightspace.

1. Create a GitHub repository using your own account. A private repository is suitable if the instructor/grader is explicitly granted access; otherwise choose a permitted accessible destination. Do not include private credentials or runtime session secrets.
2. From the prepared local repository, authenticate using your normal Git/GitHub workflow, then run:

```bash
git remote add origin https://github.com/YOUR-ACCOUNT/YOUR-REPOSITORY.git
git push -u origin main
```

Replace the example account/repository with the actual destination. The example above is not a project link.

3. Verify the remote contents and grader access. Compare `git ls-remote origin refs/heads/main` with `git rev-parse HEAD`.
4. Update `docs/submission_status.json` with the verified URL and `github_publication_verified: true`, then regenerate the Word report with `python scripts/build_final_report.py`. Review its layout and commit/push the updated report and status file. The report's first and last pages read the same status file.
5. Rebuild the ZIP, open it, and confirm that the report contains the real URL. Submit through Brightspace under the teacher's archive naming convention.

The Git repository contains final inherited artifacts in `parts/part1`, `parts/part2`, `parts/part3` and Part IV in the repository root. `runtime/`, real `.env` files, caches and session secrets are ignored. `demo_snapshot/` contains public and deliberately synthetic frozen demonstration material only.
