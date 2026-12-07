---
name: address-pr-comments
description: Fetch unresolved review threads on a GitHub PR, critically evaluate each comment, implement fixes where warranted, reply to reviewers, and resolve the threads. Use when the user asks to address, respond to, or work through PR review comments.
---

# Address PR Comments

## Setup

Gather context:
- Repo (`owner/repo`): `gh repo view --json nameWithOwner --jq '.nameWithOwner'`
- PR number (current branch): `gh pr view --json number,state --jq '{number, state}' 2>/dev/null`

If the user provides a PR number explicitly, use that instead of the value above.

If the PR state is not `OPEN`, stop and report to the user — replying or resolving threads on a merged/closed PR is usually noise, and threads on merged PRs may be locked.

Split the repo value on `/` to get `OWNER` and `REPO`. Use the PR number as `PR_NUMBER`. These three variables are used as literal substitutions in all commands below.

## Fetch all open review threads

Use the repo and PR number to run this GraphQL query:

```
gh api graphql -f query='
query($owner: String!, $repo: String!, $pr: Int!) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $pr) {
      reviewThreads(first: 100) {
        pageInfo { hasNextPage }
        nodes {
          id
          isResolved
          isOutdated
          comments(first: 20) {
            nodes {
              id
              databaseId
              body
              path
              line
              diffHunk
              author { login }
            }
          }
        }
      }
    }
  }
}' -F owner=OWNER -F repo=REPO -F pr=PR_NUMBER
```

Only process threads where `isResolved = false`.

If `pageInfo.hasNextPage` is `true`, warn the user that the PR has more than 100 review threads and only the first 100 were fetched. Threads with more than 20 comments are truncated to the first 20 — enough context in practice, but check the latest comment's intent, not just the first.

## For each unresolved thread

Work through threads one at a time. For each:

### 1. Critically evaluate the feedback

Think carefully about the comment before doing anything:
- Is the concern valid? Does it point to a real bug, unclear code, or a genuine improvement?
- Or is the suggestion incorrect, already addressed, or not worth the trade-off?
- Be honest — not all review comments deserve code changes.

### 2. Implement the fix (when warranted)

If the feedback is valid and actionable, make the change:
- Read the file at the indicated `path`
- Make a focused, minimal fix that addresses the concern
- Do not refactor unrelated code while here

If the feedback is not actionable (wrong, irrelevant, already handled, or a matter of preference you disagree with), skip the code change and explain why in the reply.

### 3. Reply to the thread

Post a kind, concise reply to the first comment in the thread using its `databaseId`:

```
gh api repos/OWNER/REPO/pulls/comments/COMMENT_DATABASE_ID/replies \
  -X POST -f body="REPLY_BODY"
```

Reply tone guidelines:
- If you made a change: thank the reviewer and describe what you changed in 1–2 sentences. Be genuine, not sycophantic.
- If you didn't make a change: acknowledge the point respectfully, explain your reasoning briefly. Don't be defensive.
- Keep it short — one paragraph max.

If the reply fails (e.g. permissions, thread locked), report the failure to the user and skip the resolve step for that thread.

### 4. Resolve the thread

```
gh api graphql -f query='
mutation($threadId: ID!) {
  resolveReviewThread(input: {threadId: $threadId}) {
    thread { isResolved }
  }
}' -F threadId=THREAD_ID
```

If the mutation fails (e.g. you lack permission to resolve someone else's thread), tell the user — the reply still stands, and the reviewer can resolve it themselves.

## Summary

After processing all threads, print a brief summary:
- Total threads addressed
- How many resulted in code changes
- How many were resolved without changes (and the gist of why)
- Any threads that could not be replied to or resolved, and why
