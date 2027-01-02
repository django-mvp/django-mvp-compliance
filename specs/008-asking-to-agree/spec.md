# FS-008: Asking a signed-in person to agree

**Serves**: G3 (A user who has not accepted the current version is asked to before they continue), G5 (The pages look and behave like the rest of the site without the project writing templates)

A signed-in person who has not accepted the version in force of a document people agree to is asked to on one page, `<prefix>/agree/`, drawn inside the project's django-mvp shell. The page lists every document outstanding for them, each with its version in force, a link that opens that exact version in a new tab, what changed since they last agreed and a link to the comparison, and a toggle. One submission records an acceptance of each version they agreed to, all or nothing. Whether they are sent on is then read from the stored acceptances, never from the submission: a person is sent on once no enforced document is outstanding for them, to the address they were heading for when it is on the same site, and otherwise to a default the project sets. When nothing could be recorded they are shown the page again and told so. Each document's enforcement decides whether it is required there or optional: a compliance editor turns it off for a document people may accept in their own time, such as a cookie policy, and that document is still offered and never keeps anybody on the page. The page itself stops nobody. A developer sends a person to it from code with `next`, or lists `AgreementMiddleware`, which sends every signed-in person with an enforced document outstanding there from any address on the site, keeps the addresses a stopped person needs reachable, lets named accounts and holders of `skip_agreement` past, and remembers only that a person is clear, for a delay the project sets. The system checks report a check that cannot work as configured.

## User stories

### US-1 — A signed-in person agrees to an outstanding document and carries on — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a signed-in person with one outstanding document, **When** they open the page, **Then** it lists that document with the number of its version in force and a link that opens the page of that exact version (`?version=`) in a new tab, and the page carries none of the wording.
2. **Given** that page, **When** they agree and submit, **Then** an acceptance of the version they were shown is recorded for them, and they are sent to the address they were heading for.
3. **Given** a person who opened the page and submitted nothing, **When** the records are read, **Then** no acceptance exists: opening the page records nothing.
4. **Given** a person on the page with an enforced document outstanding, **When** they submit without agreeing to it, **Then** nothing is recorded, and they are shown the page again and told that every document marked required needs their agreement.
5. **Given** a visitor who is not signed in, **When** they request the page, **Then** they are sent to sign in, and after signing in they are back on the page with the same destination.
6. **Given** a person who accepted an earlier version of a document that now has a newer version in force, **When** they open the page, **Then** they are asked about the version in force, and agreeing adds a second acceptance and leaves the first as it was.
7. **Given** a notice, a document people agree to with nothing published, and one whose only version is pending, **When** anyone opens the page, **Then** none of them is shown and none can be agreed to there.
8. **Given** a person who agreed and was sent on, **When** they submit the same agreement again, for instance by going back in the browser, **Then** they still hold one acceptance of that version and are sent on as before.
9. **Given** a submission naming a version the person was not shown as outstanding, such as a replaced version, a draft, a pending version or a notice's version, **When** it is processed, **Then** no acceptance of that version is recorded.
10. **Given** a submission made without the page's CSRF token, as one sent from another site would be, **When** it arrives, **Then** it is refused and nothing is recorded, also in a project that runs no `CsrfViewMiddleware`.
11. **Given** a project that keeps the connecting address (`MVP_COMPLIANCE_RECORD_IP_ADDRESS`), **When** a person agrees on the page, **Then** the acceptance holds the request's address; with the setting off it holds none.
12. **Given** a document whose name contains markup, **When** the page lists it, **Then** the name reads as written and none of it is interpreted.

### US-2 — A signed-in person is asked again when their agreement could not be recorded — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person who submits agreement while the acceptance cannot be stored, **When** the submission is processed, **Then** they are not sent on, whatever else they agreed to; they are shown the page again, told their agreement was not recorded, and the toggles they had switched on are still on.
2. **Given** that failure, **When** the records are read, **Then** the person holds no acceptance from that submission, and the document is still outstanding for them.
3. **Given** a person shown the page again after a failure, **When** they submit again and the acceptance is stored, **Then** they are sent to the destination they were first heading for.
4. **Given** a person who agreed to several documents in one submission, **When** storing any one of those acceptances fails, **Then** none of that submission's acceptances is kept and all of those documents are still outstanding.
5. **Given** a submission processed without an error being raised, **When** the stored acceptances still leave an enforced document outstanding, **Then** the person is shown the page again and is not sent on.
6. **Given** a failure, **When** the person is shown the page again, **Then** nothing on the page says what caused it, and the failure is logged at error level, with its traceback, on the `mvp_compliance.views` logger.

### US-3 — A signed-in person deals with several outstanding documents in one sitting — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person with three outstanding documents, **When** they open the page, **Then** all three are listed, each with a link to the page of its own version in force and its own toggle.
2. **Given** that page, **When** they agree to all three and submit once, **Then** three acceptances are recorded, one per version, and they are sent to their destination with one redirect.
3. **Given** that page, with all three documents enforced, **When** they agree to two and submit, **Then** those two acceptances are recorded, and they are shown the page again with only the third.
4. **Given** a person shown the page again with what remains, **When** they agree to it and submit, **Then** they are sent to the destination they were first heading for.
5. **Given** a person with several outstanding documents, **When** they open the page on separate occasions, **Then** the documents are in the same order each time: the required ones first, and each group in name order, the order the document pages list them in.
6. **Given** a new version of one document published after the person opened the page and before they submitted, **When** they submit agreement to everything they were shown, **Then** the documents whose versions are still in force are recorded, nothing is recorded for the version that was replaced, and they are shown the page again with the version now in force and a message that a document changed while they were reading.
7. **Given** a document published for the first time while the person is on the page, **When** they submit, **Then** nothing is recorded for it, and they are shown the page again with it and the same message.
8. **Given** a document on the page that stopped being outstanding before the person submitted, because they accepted it in another window or it was made a notice, **When** they submit, **Then** it is passed over, the rest are recorded, and the submission is not treated as a failure.
9. **Given** one outstanding document or ten, **When** the page is opened and when everything on it is agreed to, **Then** each costs the same number of database queries.

### US-4 — A signed-in person agrees to what is required and leaves the rest for later — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person with an enforced document and one that is not enforced both outstanding, **When** they open the page, **Then** both are offered, the enforced one marked required and the other optional.
2. **Given** that page, **When** they agree to the enforced one only, **Then** that acceptance is recorded and they are sent on to the address they were to return to.
3. **Given** that page, **When** they agree to both, **Then** both acceptances are recorded and they are sent on.
4. **Given** that page, **When** they agree to the optional one only, **Then** it is recorded and they are shown the page again, because an enforced document remains.
5. **Given** a person whose only outstanding documents are not enforced, **When** they are sent to the page with an address to return to, whatever that address is, **Then** they are sent on at once, to it when the page follows it and otherwise to the default destination, and are not shown the page.
6. **Given** that person, **When** they open the page with no address to return to, **Then** the page is shown, offering those documents.
7. **Given** that person on the page, **When** they submit it having agreed to some, all or none of the documents, **Then** whatever they agreed to is recorded and they are sent on to the default destination.
8. **Given** a person with nothing outstanding at all, **When** they request the page with or without an address to return to, **Then** they are sent on at once and shown nothing.
9. **Given** a document whose enforcement is switched off, or on, after the person opened the page, **When** they submit, **Then** the submission is judged against the documents as they stand when it is processed.
10. **Given** a project that has not listed the middleware and a document that is not enforced, **When** the project's own code sends a person to the page, **Then** the page treats that document as optional, exactly as it does with the check on.

### US-5 — A signed-in person sees what changed since they last agreed — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person who accepted an earlier version of a document, and versions published since that carry summaries (FS-002), **When** they open the page, **Then** the document's row shows the summary of every version published since the one they accepted, newest first, each under its number.
2. **Given** one of those versions was published without a summary, **When** they open the page, **Then** that version is left out and the others are shown.
3. **Given** a person who accepted several versions of a document, **When** they open the page, **Then** the summaries shown are those of the versions published after the latest one they accepted.
4. **Given** a person who has never accepted any version of a document, **When** they open the page, **Then** no summary is shown for it.
5. **Given** a summary containing markup, **When** it is shown, **Then** it reads as written and none of it is interpreted.
6. **Given** a person who accepted an earlier version of a document, **When** they open the page, **Then** the row has a "See what's changed" link to the comparison (FS-005) of the newest version they accepted with the version asked about, which opens in a new tab and leaves the form and its destination as they were.
7. **Given** a person who accepted versions 1 and 2 of a document while version 4 is in force, **When** the comparison is offered, **Then** it compares version 2 with version 4.
8. **Given** a person who has never accepted any version of a document, **When** they open the page, **Then** that row offers no comparison.
9. **Given** a person who opens the comparison from the page, **When** the records are read, **Then** opening it has recorded nothing.
10. **Given** several outstanding documents, some agreed to before and some not, **When** the page is opened, **Then** each document agreed to before offers its own comparison and the others offer none, and the number of database queries does not grow with the number of documents or of summaries shown.

### US-6 — A signed-in person is stopped wherever they go until they agree to what is enforced — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a site that lists the middleware and a signed-in person who has not accepted the version in force of an enforced document, **When** they request any address that is not kept reachable, **Then** the view of that address does not run, and they are redirected to the page that asks with the address they requested, query string included, as `next`.
2. **Given** the same person, **When** they agree to the enforced document on the page, **Then** they arrive at the address they first asked for, and every later request is served normally.
3. **Given** a person who has accepted the version in force of every enforced document, or whose only outstanding documents are not enforced, **When** they request any address, **Then** it is served normally.
4. **Given** a visitor who is not signed in, **When** they request any address, **Then** it is served exactly as it would be without the check.
5. **Given** a person who is being stopped, **When** they request the page that asks, any other page the package serves, or the address that signs them out, **Then** each is served and none redirects.
6. **Given** a person who is being stopped, **When** their browser requests a file beneath `STATIC_URL` or `MEDIA_URL`, **Then** the file is served.
7. **Given** a person who is being stopped, **When** they submit a form to an address that is not kept reachable, **Then** the submission does not reach its view and they are redirected to the page that asks with no address to return to.
8. **Given** a person who is being stopped, **When** an htmx request for part of a page is refused, **Then** the answer is a `200` with an `HX-Redirect` header naming the page that asks, so the whole window goes there, with no address to return to; a boosted link, which loads a whole page, keeps its address.
9. **Given** a person with two enforced documents outstanding, **When** they request any address, **Then** they are redirected once, to the one page that asks.
10. **Given** a person who is being stopped, **When** they request an address that resolves to nothing, **Then** they are redirected to the page that asks rather than shown "not found".

### US-7 — A compliance editor decides which documents stop a person — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

Enforcement is chosen on the document's form in the admin (FS-002); this is what the choice does.

**Acceptance scenarios**

1. **Given** a document people agree to that is not enforced, with a version in force, **When** a signed-in person who has not accepted it requests any address on a site that lists the middleware, **Then** they are not redirected, and the document is still offered to them on the page that asks.
2. **Given** an enforced document and one that is not, both outstanding for a person, **When** the person's acceptance of the enforced one is recorded, **Then** they are no longer redirected.
3. **Given** an enforced document with recorded acceptances, **When** its enforcement is switched off, through the admin or from code, **Then** no version and no acceptance changes, and people who have not accepted it stop being redirected once the change has reached them.
4. **Given** a document that is not enforced, **When** its enforcement is switched on, **Then** people who have not accepted its version in force are redirected once the change has reached them.
5. **Given** a notice marked as enforced, **When** anyone requests any address, **Then** nobody is redirected because of it.
6. **Given** an enforced document that has only drafts, **When** anyone requests any address, **Then** nobody is redirected because of it.
7. **Given** a notice that is enforced, **When** it is made a document people agree to, **Then** it starts stopping the people who have not accepted its version in force once the change has reached them.
8. **Given** a person who accepted an enforced document's version in force, **When** a new version is published, **Then** they are stopped again once the change has reached them, because enforcement is measured against the version in force.

### US-8 — A developer asks which enforced documents a person has outstanding — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person, **When** `Document.objects.enforced_outstanding_for(user)` is read, **Then** it names exactly the enforced documents people agree to whose version in force that person has not accepted: the documents the check stops them over.
2. **Given** a document that is not enforced, **When** `Document.objects.outstanding_for(user)` is read for a person who has not accepted it, **Then** it is still among the answer, and an acceptance of it can be recorded like any other.
3. **Given** one enforced document or ten, **When** `enforced_outstanding_for(user)` is read, **Then** it costs the same number of database queries.
4. **Given** the page that asks, **When** it marks entries required, **Then** the required entries are exactly the documents `enforced_outstanding_for(user)` names.
5. **Given** a document created without anyone choosing, **When** its enforcement is read, **Then** it is enforced.
6. **Given** an installation whose documents existed before the package knew enforcement, **When** it migrates, **Then** every existing document is enforced and no version or acceptance is dropped or changed.

### US-9 — A developer sends a person to the page from their own code — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a developer who sends a person to `mvp_compliance:agree` with `next` naming an address on the same site, **When** the person agrees to everything required, **Then** they are sent to that address.
2. **Given** a person with no enforced document outstanding, **When** they are sent to the page with `next`, **Then** they are sent on to it at once and are shown nothing.
3. **Given** a `next` that points to another host, is protocol-relative, has a scheme other than `http` or `https`, or uses `http` when the request came over HTTPS, **When** the person would be sent on, **Then** it is not followed, and they are sent to the default destination.
4. **Given** no `next`, **When** the person would be sent on, **Then** they are sent to the default destination.
5. **Given** a project that sets `MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL` to a path or a URL name, **When** a person is sent on with no usable destination, **Then** they arrive at the address it names; with no setting they arrive at `/`.
6. **Given** a `next` that is the page itself, written with a query string, without its trailing slash, percent-encoded or as `.`, **When** the person would be sent on, **Then** they are sent to the default destination and not round the page again; an address that only begins like the page's is followed.
7. **Given** a person who has to be shown the page more than once, after a failure or after agreeing to part of what is outstanding, **When** they finally have nothing required left, **Then** they are sent to the destination they were first given.
8. **Given** a first visit with no usable destination, **When** the person later submits the page, **Then** the submission follows the default destination the first visit put into the form.

### US-10 — A developer mounts the page and gets it inside the site's shell — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that mounts the package's addresses and writes no template for this page, **When** a person with something outstanding opens it, **Then** it renders inside the project's django-mvp shell, titled "Documents to agree to", with that title as its whole breadcrumb trail.
2. **Given** a project that does not mount the package's addresses, **When** it starts and runs its system checks, **Then** nothing fails, and recording acceptances from code works as before.
3. **Given** a document created under the slug `agree` without validation, **When** the page's address is requested, **Then** it answers with the page that asks, never with the document.

### US-11 — A developer adjusts the page by subclassing its view — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the package's view, **When** it asks `AgreementView.is_optional(document)` for each outstanding document, **Then** a document is optional exactly when it is not enforced.
2. **Given** a project's own view that overrides `is_optional()`, **When** the page is shown and submitted, **Then** the rows it answers true for are marked optional, their toggles carry no `data-required`, and the person is sent on without them.
3. **Given** a project's own view that overrides `record_agreed(versions)`, **When** a submission agrees to something, **Then** it is called once, inside a database transaction, with the versions in force of the documents agreed to, and a `DatabaseError` or `RecordError` it raises is treated as a write that failed.
4. **Given** a project that routes the page's address to its own subclass ahead of the package's include, **When** a person who is being stopped requests that address, **Then** the check serves it, as it would the package's page.

### US-12 — A developer switches the check on for the whole site — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that lists `mvp_compliance.middleware.AgreementMiddleware` after `AuthenticationMiddleware` and marks up no view, **When** signed-in people with an enforced document outstanding request any address, **Then** they are stopped as US-6 describes.
2. **Given** a project that has not listed the middleware, **When** a person with an enforced document outstanding requests any address, **Then** nobody is redirected, so installing or upgrading the package changes no request.
3. **Given** a project that lists the middleware but does not mount the package's addresses, or lists it before anything identifies the signed-in user, **When** requests arrive, **Then** they are let through and nobody is redirected to an address that does not exist.
4. **Given** a signed-in person already found to have nothing stopping them, **When** they request further pages within the delay, **Then** the check adds no database query to those requests.

### US-13 — A developer is told when the check is set up so it cannot work — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** the middleware listed and the page that asks with no address, **When** the system checks run, **Then** `mvp_compliance.E001` is reported with the `include()` line to add.
2. **Given** the middleware listed with no `AuthenticationMiddleware`, or subclass of it, before it, **When** the checks run, **Then** `mvp_compliance.E002` is reported naming where to list it; a project's own subclass ahead of it is enough.
3. **Given** `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS` or `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` given as a string, **When** the checks run, **Then** `mvp_compliance.E003` is reported for it.
4. **Given** `MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL` that is not a number, a boolean included, **When** the checks run, **Then** `mvp_compliance.E004` is reported.
5. **Given** a project that has not listed the middleware, or has configured it correctly, **When** the checks run, **Then** nothing is reported.

### US-14 — A developer keeps a project's own addresses reachable — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a project that lists an address in `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS`, **When** a person who is being stopped requests it or an address beneath it, **Then** it is served.
2. **Given** the same project, **When** that person requests an address that is not listed and not kept reachable by default, **Then** they are redirected.
3. **Given** a project that lists addresses of its own, **When** a person who is being stopped requests the page that asks, a document's page or the address that signs them out, **Then** each is still served.
4. **Given** a listed address, **When** a person who is being stopped requests an address that only begins with the same characters and is not beneath it, **Then** they are redirected.
5. **Given** entries in the list, **When** they are compared, **Then** each is compared with the path after the prefix the site is served under, an entry without its trailing slash covers the same addresses, an empty entry covers nothing and `/` covers every address.

### US-15 — A developer lets particular accounts past — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** an account whose sign-in value is listed in `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS`, with an enforced document outstanding, **When** it requests any address, **Then** it is served.
2. **Given** an account that holds `mvp_compliance.skip_agreement`, directly or through a group, with an enforced document outstanding, **When** it requests any address, **Then** it is served; a superuser holds it.
3. **Given** an account that is let past, **When** it requests any address, **Then** no acceptance is created and what it has outstanding is unchanged.
4. **Given** an account that is neither listed nor holds the permission, **When** it requests an address with an enforced document outstanding, **Then** it is redirected.
5. **Given** an account let past by the permission, **When** the permission is taken away, **Then** it is redirected on its next request with an enforced document outstanding.
6. **Given** people with nothing enforced outstanding, and a listed account, **When** they request pages, **Then** deciding whether to let them past adds no database query.
7. **Given** a listed name that matches no account, **When** anyone requests any address, **Then** nothing changes and nothing fails.

### US-16 — A developer chooses how soon a change reaches people — **delivered**

Delivered before this spec was written; described from the code in https://github.com/django-mvp/django-mvp-compliance/pull/247

**Acceptance scenarios**

1. **Given** a person found to have nothing stopping them, **When** a new version of an enforced document is published, a document's enforcement is switched on or a notice is made a document people agree to, **Then** they are redirected on a request made no later than `MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL` seconds after the change.
2. **Given** a project that sets the interval to `0`, **When** such a change is made, **Then** every person it stops is redirected on their very next request, and nothing is kept in the session.
3. **Given** a project that sets no interval, **When** the check runs, **Then** the interval is sixty seconds.
4. **Given** a person who is being stopped, **When** their acceptance is recorded, **Then** they are let through on their next request whatever the interval.
5. **Given** a person whose acceptance could not be recorded, **When** they request any address, **Then** they are still redirected whatever the interval.
6. **Given** a finding kept under a longer interval, or one that is not a number or is dated in the future, **When** the check reads it, **Then** it is not honoured and the person is asked about afresh.

## Behaviour

### The page

`AgreementView`, at `mvp_compliance:agree` (`<prefix>/agree/`), is a `LoginRequiredMixin` page drawn from `mvp_compliance/agreement.html`, which extends django-mvp's `page_view.html`. Its route is listed ahead of the document route, so the address never answers with a document, and `agree` is one of the reserved slugs (FS-001). It is titled "Documents to agree to", for one document as for several, and the title is its whole breadcrumb trail. The line under the title reads "You will not be able to use the app without agreeing to all required documents." when any row is required and "Agreeing is optional." when none is; issue https://github.com/django-mvp/django-mvp-compliance/issues/205 reports that the first is not true on a site without the middleware.

The rows come from `AgreementView.get_entries()`: `Document.objects.outstanding_for(user).in_force()` in name order, one entry per document with its `version` in force, whether it is `optional`, the `changes` and the `since` version (below), sorted so the required entries come first. Notices, documents with only drafts or a pending version, and documents the person has accepted at their version in force are never listed (FS-007). Each row is the `c-compliance.outstanding` component (`cotton/compliance/outstanding.html`) inside one card: the document's name, a "Required" or "Optional" badge, "v" and the version's number, a "View document in full" link to `mvp_compliance:document` with `?version=` that opens in a new tab, the comparison link and summaries when there are any, a hidden `listed` field carrying the version's id, and an "I agree" toggle named `agree` whose value is the version's id, its label naming the document for screen readers. A required row's toggle carries `data-required` and `aria-required`, and after a submission that left it off, `aria-invalid` and `aria-describedby` naming the message, `agreement-missing`. One button ends the list: "Agree and continue" when anything is required, "Continue" when nothing is. Messages about the page as a whole sit above the title, in the `page.header` block: one when the agreement was not recorded, one when something required was left, one when a document changed while the person was reading. The button is never disabled; the server refuses a submission that leaves something required and says so in the message. The page has no button for declining; a person leaves by the site's own navigation, and leaving records nothing. Nothing in the package links to the page. The page applies `csrf_protect` itself. Every string it shows is translatable and none says that a person or a site is compliant.

### Recording a submission

`AgreementView.post()` reads the entries again and takes from the submission only the versions in force of documents outstanding for that person: any other value, a replaced version, a draft, a pending version, a notice's version or text that names nothing, is passed over. It compares the submitted `listed` values with those entries to tell whether the list changed since it was drawn. When anything was agreed to, it calls `AgreementView.record_agreed(versions)` inside `transaction.atomic()`; the package's `record_agreed()` calls `Acceptance.objects.record_many()` (FS-007) with the request, so the connecting address is held when the project keeps it and a version already accepted is passed over. A `DatabaseError` or a `RecordError` keeps nothing of the submission, is logged with `logger.exception()` on `mvp_compliance.views`, and draws the page again with `failed` and the toggles that were on still on; anything else is left to raise. The query count of showing the page and of a submission does not grow with the number of documents or summaries.

### When the page lets a person go

After a submission the page reads what is outstanding again, from the stored acceptances. When no entry left is required, the person is sent on to the destination; otherwise the page is drawn again with `changed`, when the list read before the write no longer matched what was listed, or `missing`. A change that lands in the instant between that read and the write can store an acceptance of a version just replaced, or be drawn as a failed write; the person is asked again in both cases, because the decision is read after the write (ADR 0021).

On a request to open the page, a person with nothing outstanding is sent on at once, with or without `next`. A person whose outstanding documents are all optional is sent on at once when the request carries `next`, whatever its value, and is shown the page when it carries none; after they submit it they are sent to the default destination whatever they agreed to. Anyone with something required outstanding is shown the page. The rule is the same with or without the middleware, and on a site where every document is enforced it sends a person on exactly when nothing is outstanding.

### The destination

The destination is `next` from the submitted form or the query string. `AgreementView.get_destination()` follows it only when `url_has_allowed_host_and_scheme()` accepts it for the request's own host, requiring HTTPS when the request came over HTTPS, and `AgreementView.is_own_address()` says it is not the page itself, however written. Anything else, or nothing, is replaced by `resolve_url(MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL)`, a path or a URL name, `/` when unset, followed as written. The page writes the destination into its form on every response, so it survives a failed write, a partial agreement and signing in. The destination travels with the request and is never stored.

### What changed since a person last agreed

For each entry, `changes` is the published versions of that document that carry a summary and were published after the latest version the person accepted, newest first (`Version.objects.published().since_last_accepted_by(user)`), and `since` is the newest version they accepted, read from `Acceptance.objects.for_person(user)`. A person who never accepted the document has neither. Summaries are escaped and keep their line breaks. The "See what's changed" link goes to `mvp_compliance:comparison` with `from` the `since` number and `to` the version asked about, opens in a new tab, and is the same comparison any visitor reaches at that address (FS-005). Both are read in two queries for the whole page.

### Enforcement

`Document.enforced` is a boolean, `True` unless someone chooses otherwise, added for existing documents by `0002_document_enforced` with every row enforced. It is never frozen by publication and can be changed at any time, from the admin (FS-002) or from code, without touching a version or an acceptance. It never applies to a notice. `Document.objects.enforced_outstanding_for(user)` is `outstanding_for(user)` narrowed to `enforced=True`, one query; it is what the check asks, and the page's required rows are the same documents. `outstanding_for()` itself ignores enforcement (ADR 0009, FS-007). Enforcement takes effect only on a site that lists the middleware; without it, it still decides which rows the page marks required.

### The site-wide check

`AgreementMiddleware` does nothing until a project lists it in `MIDDLEWARE` after `AuthenticationMiddleware`. For a request it lets through a visitor who is not signed in, or a request with no `user`. For a signed-in person it serves the request, in this order, when: a finding that they are clear is in the session (`mvp_compliance_clear_since`) and younger than the interval; their `get_username()` is in `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS`; `enforced_outstanding_for(user)` is empty, in which case the finding is written when the interval is above zero; they hold `mvp_compliance.skip_agreement`; `mvp_compliance:agree` does not reverse; or the address is kept reachable. Otherwise the view does not run. An htmx request (`HX-Request: true`) is answered `200` with `HX-Redirect`: the page's address with `next` for a boosted `GET`, without it otherwise. A `GET` or `HEAD` is redirected to the page with `next` set to `request.get_full_path()`, percent-encoded; any other method is redirected without it. The decision is taken in `__call__`, so an address that resolves to nothing is stopped like any other. Requests authenticated inside the view, as Django REST framework does, look anonymous when the check runs and are never stopped, and a stopped script `fetch()` receives the page with a `200`; issue https://github.com/django-mvp/django-mvp-compliance/issues/200 covers both.

### What stays reachable

`AgreementMiddleware.is_reachable(request)` answers for a person who would otherwise be stopped. It keeps reachable the page that asks, matched by `request.path`, so a project's own view routed at that address counts; every address that resolves in the `mvp_compliance` namespace (the document pages, the comparison, the agreed list, the copy and deletion pages where they are mounted); the sign-out addresses registered as `account_logout`, `logout` and `admin:logout`; paths beneath `STATIC_URL` and `MEDIA_URL`, each covering nothing when unset, equal to the site root under the current script prefix, or naming another host, scheme-relative included; and paths beneath an entry of `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS`, compared with `request.path_info`. "Beneath" is read a path segment at a time. Nothing else is reachable: the admin is stopped like any other address, and so is a sign-out at an address the project does not list. django-allauth's page for confirming who you are is not kept reachable, so a stopped person cannot reach the copy of their data or the deletion page; issue https://github.com/django-mvp/django-mvp-compliance/issues/197 covers it.

### Letting accounts past

A listed name is compared with `user.get_username()` exactly and costs no query. The permission is declared on `Document.Meta.permissions` as `skip_agreement`, "Can continue without accepting enforced documents", is created by the migration that added `enforced`, and is checked with `user.has_perm()`, so a superuser holds it. It is asked only of a person the outstanding query has just said would be stopped, and its answer is never remembered, so a person with nothing enforced outstanding costs no permission query and a holder who loses it is stopped on the next request. Being let past records nothing and changes nothing outstanding. Issue https://github.com/django-mvp/django-mvp-compliance/issues/199 notes that a listed name outlives the account it named.

### The delay

`MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL`, sixty seconds when unset, is how long the finding that a person is clear is believed. Only that finding is kept, as the POSIX time it was made, so a project that shortens the interval is not held to findings made under a longer one; a value that is not a number, or is dated in the future, is treated as absent. A person who is being stopped has nothing kept and is asked about on every request, so a recorded acceptance lets them through at once and a failed one never does. With `0` nothing is written. `logout()` flushes the session, and so does `login()` when a different account signs in, so a finding never passes between accounts. Issue https://github.com/django-mvp/django-mvp-compliance/issues/198 reports that writing the finding extends a session's expiry, that the finding does not record whose it is, and that the answers sending a person to the page can be cached.

### The system checks

`check_agreement_middleware()`, registered from `MvpComplianceConfig.ready()`, reports nothing unless `mvp_compliance.middleware.AgreementMiddleware` is in `MIDDLEWARE` by that dotted path, so a project's own subclass gets none. It then reports `mvp_compliance.E001` when `mvp_compliance:agree` does not reverse; `mvp_compliance.E002` when no entry before it is `AuthenticationMiddleware` or a subclass, each entry being imported by `identifies_the_user()`; `mvp_compliance.E003` for each of `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS` and `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS` given as a string; and `mvp_compliance.E004` when the interval is not a number or is a boolean. Issue https://github.com/django-mvp/django-mvp-compliance/issues/199 lists the values these do not catch.

## Decisions

Full reasoning, rejected alternatives and history: [decisions.md](decisions.md). Research: [research.md](research.md). The maintainer's notes: [planning-notes.md](planning-notes.md).

- **The page stops nobody; the middleware decides who is sent there**, and is off until a project lists it (ADR 0024).
- **The page asks about everything outstanding, and lets a person go once nothing enforced is left**, so the page and the check agree on who may carry on.
- **Each document is agreed to separately, in one submission**, and agreeing to part of the list is recorded.
- **The page lists and links; it carries no wording.** The link names the exact version the acceptance will point at; whether it was opened is not tracked.
- **A submission's acceptances are stored together or not at all**, in one batch through `record_many()` (ADR 0022).
- **Whether a person is let through is read from the stored acceptances, never from the submission** (ADR 0021).
- **A version replaced while a person was reading it is not recorded**, and the list is not locked while a submission is processed.
- **Only a same-site destination is followed**, with a default the project sets.
- **With an address to return to, a person who owes nothing required is sent straight on; with none, the optional documents are shown.**
- **Not agreeing leaves no record.**
- **A new document is enforced, and enforcement never changes what is outstanding** (ADR 0023).
- **The check remembers only that a person is clear, in the session, for a short delay** (ADR 0025).
- **A project keeps addresses reachable by listing them, and lets accounts past by name or by a permission the package provides.**
- **A summary covers one step and the comparison every step since the newest version accepted**; every comparison link reads the same.

## Out of scope

- Documents, versions, the kind, the slug and the reserved slugs: FS-001.
- Choosing a document's enforcement on its form in the admin, and the column in the documents list; writing a version's summary: FS-002.
- Pending versions and translations: FS-003.
- The document pages the page links to: FS-004.
- The comparison page itself: FS-005.
- The acceptance record, `record_many()` and `outstanding_for()`: FS-007.
- The account area's list of what a person agreed to, which also offers the comparison: FS-009.
- Replacing the page's template, what the template receives, the row component and the script's contract: FS-014.
- The demo's own agreement view, whose write fails for one account: FS-015.
- Reading a document in one's own language: issue https://github.com/django-mvp/django-mvp-compliance/issues/156, with no spec yet.
- Cookie choices, which a visitor gives and can change: roadmap item R8, with no spec yet.
- Recording a refusal, withdrawing an acceptance, and asking or checking a visitor who is not signed in: not part of the package. Requiring visitors to sign in elsewhere on the site is the project's own business.

## Code

- `mvp_compliance/views.py` (`AgreementView` with `template_name`, `page_title`, `redirect_field_name`, `get_breadcrumbs`, `get_page_lead`, `is_optional`, `get_entries`, `get_destination`, `is_own_address`, `record_agreed`, `get`, `post`, `get_context_data`; the module's `logger`)
- `mvp_compliance/middleware.py` (`AgreementMiddleware` with `__call__` and `is_reachable`, `CLEAR_SINCE_KEY`; settings `MVP_COMPLIANCE_AGREEMENT_CHECK_INTERVAL`, `MVP_COMPLIANCE_AGREEMENT_EXEMPT_USERS`, `MVP_COMPLIANCE_AGREEMENT_EXEMPT_URLS`)
- `mvp_compliance/checks.py` (`check_agreement_middleware`, `identifies_the_user`, `AGREEMENT_MIDDLEWARE`, `LIST_SETTINGS`; `mvp_compliance.E001` to `mvp_compliance.E004`), registered in `mvp_compliance/apps.py` (`MvpComplianceConfig.ready`)
- `mvp_compliance/models.py` (`Document.enforced`, `Document.Meta.permissions` `skip_agreement`, `DocumentQuerySet.enforced_outstanding_for`, `DocumentManager.enforced_outstanding_for`, `VersionQuerySet.since_last_accepted_by`)
- `mvp_compliance/migrations/0002_document_enforced.py`
- `mvp_compliance/urls.py` (`agree`, ahead of the slug route)
- `mvp_compliance/templates/mvp_compliance/agreement.html`, `mvp_compliance/templates/cotton/compliance/outstanding.html`
- Setting `MVP_COMPLIANCE_AGREEMENT_REDIRECT_URL`
- Docs: `docs/pages.md` (Asking a person to agree, Sending a person to the page, Deciding which documents are required, Changing how an agreement is stored), `docs/enforcement.md`, `docs/models.md` (Enforcement, Enforced and outstanding, The permission to continue without accepting), `README.md`, `CONTEXT.md` (**Outstanding**, **Enforcement**), and `docs/adr/0021-a-person-is-let-through-on-the-stored-acceptances-never-on-the-submission.md`, `0022-a-submissions-acceptances-are-written-in-one-batch.md`, `0023-enforcement-is-set-on-the-document-and-a-new-document-is-enforced.md`, `0024-the-site-wide-check-is-a-middleware-and-is-off-until-a-project-lists-it.md`, `0025-the-check-remembers-only-that-a-user-is-clear-and-keeps-it-in-the-session.md`
