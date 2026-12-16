# Graph Report - semi-auto-job-hub  (2026-11-24)

## Corpus Check
- cluster-only mode — file stats not available

## Summary
- 332 nodes · 929 edges · 18 communities (15 shown, 3 thin omitted)
- Extraction: 95% EXTRACTED · 5% INFERRED · 0% AMBIGUOUS · INFERRED: 42 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `c31fda6a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- worldwide_crawler.py
- app.js
- email_hygiene.py
- openStudio
- renderAll
- replies.js
- runBulkSend
- bulk_mailer.py
- Any
- sync_gmail_inbox_and_sent
- escapeHtml
- dispatch_bulk_emails
- .do_POST
- build_gmail_analytics_payload
- .do_GET
- _write_sent_history
- _ShimResp
- verify_recipient_mailbox

## God Nodes (most connected - your core abstractions)
1. `crawl_and_merge_worldwide()` - 23 edges
2. `renderAll()` - 22 edges
3. `_make_raw_candidate()` - 21 edges
4. `runBulkSend()` - 20 edges
5. `showToast()` - 19 edges
6. `escapeHtml()` - 18 edges
7. `dispatch_bulk_emails()` - 17 edges
8. `getAllJobs()` - 17 edges
9. `getBulkMailerBaseUrl()` - 17 edges
10. `sync_gmail_inbox_and_sent()` - 17 edges

## Surprising Connections (you probably didn't know these)
- `build_gmail_analytics_payload()` --calls--> `normalize_job_url()`  [EXTRACTED]
  bulk_mailer.py → email_hygiene.py
- `sync_gmail_inbox_and_sent()` --calls--> `normalize_job_url()`  [EXTRACTED]
  bulk_mailer.py → email_hygiene.py
- `add()` --calls--> `normalize_job_url()`  [EXTRACTED]
  sources_catalog.py → email_hygiene.py
- `add_job()` --calls--> `validate_email_for_send()`  [EXTRACTED]
  scraper.py → email_hygiene.py
- `j_item()` --calls--> `validate_email_for_send()`  [EXTRACTED]
  scraper.py → email_hygiene.py

## Import Cycles
- None detected.

## Communities (18 total, 3 thin omitted)

### Community 0 - "worldwide_crawler.py"
Cohesion: 0.08
Nodes (48): extract_hiring_email(), extract_vn_phone_zalo(), normalize_job_url(), build_ats_profile(), build_subject_variants(), build_tailored_package(), check_ai_signs(), classify_live_job() (+40 more)

### Community 1 - "app.js"
Cohesion: 0.08
Nodes (27): ACCOUNTS_STATE, BLOCKLIST_SET, BULK_QUEUE_IDS, BULK_SEND_STATE, CATEGORY_META_DEFAULTS, closeAccountsModal(), closeCategoryPicker(), CUSTOM_JOBS (+19 more)

### Community 2 - "email_hygiene.py"
Cohesion: 0.12
Nodes (14): dns_domain_exists(), add_to_blocklist(), check_strict_mx(), flush_mx_cache(), get_blocklist(), is_blocklisted(), is_trap_or_placeholder_email(), _load_blocklist_unlocked() (+6 more)

### Community 3 - "openStudio"
Cohesion: 0.14
Nodes (23): cleanAiSignsText(), closeCustomJobModal(), copyZaloTemplate(), detectAiSigns(), downloadCurrentJobEml(), ensureJobEnriched(), getActiveSenderEmail(), getBannedPhrases() (+15 more)

### Community 4 - "renderAll"
Cohesion: 0.25
Nodes (22): clearSelection(), exportTrackerCSV(), getAllJobs(), getCategoryLabel(), getEffectiveHrEmail(), getFilteredJobs(), getJobState(), goCardsPage() (+14 more)

### Community 5 - "replies.js"
Cohesion: 0.22
Nodes (20): ANALYTICS_DATA, esc(), getApiBase(), getBucket(), getFilteredReplies(), goSentPage(), loadAnalytics(), renderChartCategories() (+12 more)

### Community 6 - "runBulkSend"
Cohesion: 0.29
Nodes (21): appendBulkLog(), checkLocalMailerHealth(), getActiveAccount(), getBulkMailerBaseUrl(), handleAddAccount(), handleDeleteAccount(), handleResetAccountQuota(), handleSwitchAccount() (+13 more)

### Community 7 - "bulk_mailer.py"
Cohesion: 0.12
Nodes (5): _load_translate_cache(), _mask_secret(), _offline_recruitment_translate(), _save_translate_cache(), translate_text_to_vi()

### Community 8 - "Any"
Cohesion: 0.35
Nodes (12): add_or_update_account(), close_pooled_smtp(), delete_account(), get_public_accounts_state(), _load_accounts_store(), mark_account_quota_exhausted(), _normalize_account_entry(), record_account_sent() (+4 more)

### Community 9 - "sync_gmail_inbox_and_sent"
Cohesion: 0.13
Nodes (7): _build_jobs_lookup(), _decode_mime_header(), _extract_email_body(), load_sent_history(), _match_job_from_email_fields(), _parse_email_date(), sync_gmail_inbox_and_sent()

### Community 10 - "escapeHtml"
Cohesion: 0.27
Nodes (12): computeCategoryCounts(), escapeAttr(), escapeHtml(), getAllCategoriesList(), getBulkJobsList(), getReplyBucket(), openCategoryPicker(), openCustomJobModal() (+4 more)

### Community 11 - "dispatch_bulk_emails"
Cohesion: 0.20
Nodes (5): build_email_message(), dispatch_bulk_emails(), _get_account_by_id_or_active(), _get_or_open_smtp(), load_local_smtp_secret()

### Community 13 - "build_gmail_analytics_payload"
Cohesion: 0.25
Nodes (5): build_gmail_analytics_payload(), _classify_reply_message(), _clean_reply_subject(), _extract_title_from_subject(), _infer_category_from_text()

### Community 14 - ".do_GET"
Cohesion: 0.33
Nodes (4): check_cv_assets(), load_cached_gmail_sync(), load_cached_gmail_sync_summary(), main()

### Community 15 - "_write_sent_history"
Cohesion: 0.40
Nodes (3): clear_sent_history(), record_sent_email(), _write_sent_history()

## Knowledge Gaps
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `crawl_and_merge_worldwide()` connect `worldwide_crawler.py` to `email_hygiene.py`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Are the 10 inferred relationships involving `crawl_and_merge_worldwide()` (e.g. with `_raw_priority()` and `crawl_ashby_boards()`) actually correct?**
  _`crawl_and_merge_worldwide()` has 10 INFERRED edges - model-reasoned connections that need verification._
- **Should `worldwide_crawler.py` be split into smaller, more focused modules?**
  _Cohesion score 0.07746478873239436 - nodes in this community are weakly interconnected._
- **Why does `JobHubRequestHandler` connect `.do_POST` to `.do_GET`, `bulk_mailer.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Should `app.js` be split into smaller, more focused modules?**
  _Cohesion score 0.07741935483870968 - nodes in this community are weakly interconnected._
- **Why does `_make_raw_candidate()` connect `worldwide_crawler.py` to `email_hygiene.py`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `email_hygiene.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12315270935960591 - nodes in this community are weakly interconnected._