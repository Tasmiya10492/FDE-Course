# Day 37 — Pilot Feedback Log

**Exercise type:** Simulated pilot-user feedback  
**Date:** 31 December 2026  
**Important:** These are practice scenarios, not feedback from actual pilot users.

## Simulated feedback 1 — Employee access

**Feedback:** An employee can access Staff Chat successfully.

**Response:** The access-control prototype allows eligible users according to the supplied synthetic user and access-rule data.

**Action:** Record the result as a simulated scenario. Real account authentication and approved user mapping are still required.

## Simulated feedback 2 — Sensitive message blocked

**Feedback:** A message containing a phone number is blocked.

**Response:** The message guard is designed to block the entire message when sensitive customer information is detected, before it reaches AI processing.

**Action:** Retain whole-message blocking for this pilot scope.

## Simulated feedback 3 — Reason for blocking

**Feedback:** The user wants to know why the message was blocked.

**Response:** Explain that the message may contain sensitive customer information and should be checked before sending again.

**Action:** Consider clearer user-facing guidance as a usability improvement. Do not reveal sensitive values in logs or error messages.

## Simulated feedback 4 — Automatic removal request

**Feedback:** The user asks whether sensitive information can be removed automatically instead of blocking the entire message.

**Response:** Automatic redaction is not part of the approved Day 36 prototype scope. It needs separate design, implementation and testing.

**Action:** Record this as a change request and assess it before making any change.
