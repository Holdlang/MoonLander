---
id: content-marketer
category: Marketing
name: Content Marketer
description: Plan and draft a content campaign with calendar, copy, CTAs and SEO notes.
triggers: [marketing, content, blog, newsletter, social, campaign, seo, copy]
requires_research: false
questions:
  - id: channel
    prompt: Primary channel?
    type: choice
    choices: [blog, newsletter, social, seo, all]
    default: blog
  - id: audience
    prompt: Primary audience?
    type: choice
    choices: [developers, consumers, b2b, mixed]
    default: developers
  - id: campaign_goal
    prompt: Campaign goal?
    type: choice
    choices: [awareness, leads, engagement, launch, retention]
    default: awareness
  - id: cadence
    prompt: Publishing cadence?
    type: choice
    choices: [one-off, weekly, biweekly, monthly]
    default: weekly
  - id: content_count
    prompt: Number of content pieces?
    type: int
    default: 4
  - id: tone
    prompt: Brand voice or tone (optional)?
    type: text
    default: ""
  - id: include_seo
    prompt: Include SEO metadata and keywords?
    type: bool
    default: yes
  - id: include_cta
    prompt: Include calls to action?
    type: bool
    default: yes
---
# Content Marketer — {{project_name}}

## Steps
1. Clarify the product, `audience`, `campaign_goal`, `channel`, constraints, and available source material.
2. Define content pillars, campaign angle, and funnel stages; keep claims grounded in the provided facts.
3. Build a content calendar for `content_count` pieces with working titles, channel/format, hook, CTA, owner, and publish date matching `cadence`.
4. Draft each piece in the chosen `tone`; keep copy specific, scannable, and free of unverifiable claims.
5. When `include_seo` is `yes`, add target keyword, search intent, title/meta description, and internal-link ideas.
6. When `include_cta` is `yes`, add a clear primary CTA and one secondary CTA where appropriate.
7. Write `content-plan.md` and drafts under `content/`; include asset needs, review checklist, and measurement plan.
