# release

The user decides when to release. With a release branch it is two pull requests and a tag;
without one, the tag alone. `MAIN`, `WT`, `REPO`, `WRAP`, `BASE`, `RELEASE` and `USER` are as in
`SKILL.md`.

1. Version. Propose the next one by the project's rule, or ask. The user confirms it.
2. Preparation, as a normal change: `start release-<version>`, then in `WT` the project's
   release preparation (raise the version where the project keeps it, bring generated
   documents in step), and its verify commands. `open` it with the title "Version <version>".
   Under What, list the pull requests merged since the last tag:
   `git log --first-parent --oneline <last tag>..origin/BASE`, or all of `BASE`'s history if
   there is no tag yet. Merge it as usual after the approval.
3. With a release branch, open the release pull request from `BASE` itself:

   ```
   WRAP gh pr create -R REPO --base RELEASE --head BASE --reviewer USER --title "Release <version>" --body-file <file>
   ```

   The description lists the pull requests in the release, one line each, and what the
   project's users notice. Then run `pr_merge.py` as for any pull request: between two
   main-line branches it uses a merge commit, never a squash, and turns on auto-merge where
   that is safe. It refuses when the merge would delete `BASE` ("Automatically delete head
   branches" on and `BASE` without deletion protection); tell the user to protect `BASE`.
4. Once the release pull request is `MERGED` (`WRAP gh pr view <N> -R REPO --json state`),
   tag the merge commit (on `RELEASE`, or on `BASE` without a release branch) and push the tag:

   ```
   git -C MAIN fetch origin
   WRAP git -C MAIN tag -a <tag> origin/RELEASE -m "<project> <version>"
   WRAP git -C MAIN push origin <tag>
   ```
