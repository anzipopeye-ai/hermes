# BK8REG10.COM - Final Bug Bounty Findings
**Date:** 2026-06-01
**Target:** https://www.bk8reg10.com (BK8 - Indonesian Judol)

---

## CRITICAL FINDINGS

### 1. Fake Winner List (Deceptive Practice)
- **Endpoint:** `GET /campaign/api/v2/p/lucky-wheel/v2/lucky-wheel-setting-detail?merchantCode=001&currency=IDR`
- **Field:** `isFakeWinnerListEnabled: true`
- **Impact:** BK8 displays fabricated winner lists to lure users into gambling. This is a deceptive practice that could violate consumer protection laws.
- **Severity:** HIGH (regulatory/legal)

### 2. Forethought AI API Key Exposure
- **Key:** `310c57ad-76c7-4801-80a0-2636fd52de3a`
- **Endpoint:** `GET /cashmarket/api/public/forethought-script?merchantCode=001&language=ID_ID&platform=web`
- **Auth:** Bearer token, origin-validated
- **Impact:** API key exposed in unauthenticated endpoint. Combined with XSS on domain = full support bot abuse.
- **Severity:** LOW-MEDIUM

### 3. Full Lucky Wheel Prize Structure Leak
- **All prize IDs, types, rewards, conditions exposed without auth**
- **duplicateMemberCheckEnabled=false on 4/6 prizes** (potential repeat exploit)
- **maxReward=null on all prizes** (no reward cap)
- **Admin username exposed:** mkt_valerie
- **Severity:** MEDIUM

---

## INFORMATIONAL FINDINGS

### 4. Exposed Configuration Files (20+ files)
All accessible without authentication:
- `/public/html/settings/bank-name.json` - 50+ payment processors
- `/public/html/contact.json` - All contact channels
- `/public/html/scripts/website-settings.json` - Full site config
- `/public/html/settings/menu-settings.json` - Game providers
- `/public/html/default_whitelabel/settings/flagsmith.json` - Feature flags
- `/public/html/default_whitelabel/settings/base-route-settings.json` - All routes
- `/public/html/settings/custom-route-settings.json` - Account structure
- And 15+ more JSON config files

### 5. reCAPTCHA Sitekey Exposed
- **Sitekey:** `6LfG15waAAAAABRHsid0K9NosEx8i2uxdj-svwpu`
- **Type:** Invisible (size=invisible)
- **Found in:** Registration page iframe

### 6. Cloudflare Turnstile Config Leak
- **Sitekey:** `0x4AAAAAAAhp-zX0GEuollVB`
- **maxLoginAttempt:** 2
- **bypass_app:** enabled

### 7. Affiliate System Data Leak
- **Endpoint:** `GET /cashmarket/api/public/validate-affiliate-parameter`
- **Returns:** refCode, campaignId, currency for any input
- **disallowRecruitSubAffiliate:** false

### 8. Admin Username Exposure
- **User:** mkt_valerie
- **Source:** Lucky wheel settings (createdBy/lastModifiedBy)

### 9. Full API Map
**Public (no auth):**
- `/cashmarket/api/v3/public/settings/GENERAL`
- `/cashmarket/api/public/auth-setting/LOGIN`
- `/cashmarket/api/public/auth-setting/REGISTER`
- `/cashmarket/api/public/validate-affiliate-parameter`
- `/cashmarket/api/public/check-seamless-enable`
- `/cashmarket/api/public/cloudflare-turnstile-setting`
- `/cashmarket/api/public/forethought-script`
- `/cashmarket/api/public/angpow-rain-settings`
- `/campaign/api/v2/p/lucky-wheel/v2/lucky-wheel-setting-detail`

**Secured (need JWT):**
- `/cashmarket/api/v3/member/login` (POST)
- `/cashmarket/api/v3/member/register` (POST)
- `/campaign/api/v2/s/lucky-wheel/v2/spin` (POST)
- `/campaign/api/v2/s/lucky-wheel/v2/winner-list` (GET)
- `/campaign/api/v2/s/lucky-wheel/v2/history` (GET)
- `/campaign/api/v2/s/lucky-wheel/v2/eligibility` (GET)
- `/campaign/api/v2/s/match-prediction/info` (GET)
- `/campaign/api/v2/s/match-prediction/predict` (POST)
- `/campaign/api/v2/s/bonus/claim` (POST)
- `/campaign/api/v2/s/deposit/submit` (POST)
- `/campaign/api/v2/s/withdrawal/submit` (POST)

---

## TECH STACK
- **Frontend:** React 19.2.4 (SPA)
- **Backend:** Spring Boot (Java)
- **WAF:** Cloudflare (active)
- **Platform:** 10.5.29b
- **Merchant Code:** 001
- **Chatbot:** Forethought AI
- **Live Chat:** Comm100 (siteId: 5000379)
- **Analytics:** Matomo, FB Pixel, GTM, Clarity, OneSignal, LuckyOrange
- **Operator:** Mettlemind Tech Ltd. (Reg: 15779, Anjouan, Comoros)
- **License:** ALSI-202504032-FI2

---

## BLOCKERS (need account for deeper testing)
1. reCAPTCHA invisible on registration
2. React controlled inputs (password field automation)
3. All spin/payment/member endpoints need JWT

## RECOMMENDED NEXT STEPS
1. Manual registration with real phone/email
2. After login: test spin endpoint with duplicateMemberCheck=false prizes
3. Test payment manipulation on deposit/withdrawal
4. Test IDOR on game launch endpoints
5. Test referral abuse (disallowRecruitSubAffiliate=false)
6. Test bypass_app=true with Turnstile
