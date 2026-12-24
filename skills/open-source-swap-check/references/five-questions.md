# The five questions

For each question: what to look for, how to read it, and what to write down. Every example was read in the project's own files on 25 December 2026. Projects change, so check again and never reuse an example as a finding.

## Contents

1. [Job](#1-job)
2. [Bill](#2-bill)
3. [Licence](#3-licence)
4. [Reach](#4-reach)
5. [Care](#5-care)

---

## 1. Job

**Question:** does it do the paid tool's job, or does it sit on top of the paid tool?

**Look for**

- Phrases such as "bring your own agent", "works with", "connect your account" and "any CLI agent". They often mean the tool drives another tool.
- The setup guide. If step one is signing in to the product you want to leave, it is an add-on.
- What the project says it does not do.

**Write down:** each of the user's jobs, and `Yes`, `Partly` or `No` with a source.

**If it is an add-on:** say so and stop the swap. It may still be worth having.

**Example:** Onlook describes itself as an alternative to v0. It also says "We don't ship our own model" and asks you to connect a Claude Code or ChatGPT/Codex account. It replaces the canvas, not the model plan.
Source: https://github.com/onlook-dev/onlook/blob/main/README.md

---

## 2. Bill

**Question:** what does it need to run, and who pays for that?

There are four bills. Fill in all four.

| Bill | Ask |
| --- | --- |
| Code | Is there a price, a paid edition or a seat limit? |
| Model or service | Does it call a model? Your API key, your subscription, a hosted plan, or a model on your own machine? |
| Machine | Does it need a server, a graphics card or Docker? |
| Time | Who installs, updates and supports it? |

**How to read it**

- **Your API key** means you pay per use. The cost follows your usage, so look for a spending cap.
- **Your subscription** means you still pay that vendor. Check that the vendor allows use from other tools.
- **A model on your machine** has no usage fee. It needs memory, and results may be weaker. Test it on the user's jobs.
- **A free hosted model** is a starting offer. Look for its limits and for what happens to your prompts.
- **No language model at all** is possible. Some tools do not need one.

**The formula for usage cost**

```text
monthly cost = runs per month x (input tokens x input price + output tokens x output price)
```

Take prices from the provider's own price page on the day you check, and give the date.

**Examples**

- Handy turns speech into text on your own computer with a local model, so there is no bill for each use.
  Source: https://github.com/cjpais/Handy/blob/main/README.md
- Strix lists "An LLM API key" and a running Docker as things you need before the first scan.
  Source: https://github.com/usestrix/strix/blob/main/README.md

---

## 3. Licence

**Question:** what may you do with it, and does one licence cover all of it?

**Look for**

- Every licence file, not only the one in the root. The script marks files that say parts have other terms.
- Folders named `pro`, `ee` or `enterprise`.
- Rules, models, icons, fonts and plugins. They may live in a different repository with a different licence.

**How to read it**

| Kind | Examples | In short |
| --- | --- | --- |
| Permissive | MIT, Apache-2.0, BSD | Use it, change it, sell it. Keep the notices |
| Copyleft | GPL, LGPL, AGPL, MPL | Free to use. If you pass on a changed version, share your changes on the same terms. With AGPL this also applies when others use your changed version over a network |
| Restricted | Functional Source License, Business Source License, Elastic License | You can read the code, but some uses are not allowed, often competing with the owner. This is not open source by the Open Source Definition |
| None | No licence file | You have no permission to copy or change it |

Running an unchanged tool inside your company is normally fine under the first two rows. The questions start when you change it and pass it on, host it for others or build it into a product.

**Examples**

- Dyad is Apache-2.0, except the folder `src/pro`, which uses the Functional Source License.
  Source: https://github.com/dyad-sh/dyad/blob/main/LICENSE
- Semgrep's engine is LGPL-2.1. Its public rules are in another repository under the Semgrep Rules License.
  Sources: https://github.com/semgrep/semgrep/blob/develop/LICENSE and https://github.com/semgrep/semgrep-rules/blob/develop/LICENSE
- nopCommerce adds a term to AGPL-3.0: every page must show "powered by nopCommerce".
  Source: https://github.com/nopSolutions/nopCommerce/blob/develop/LICENSE.md

Definition, see point 6: https://opensource.org/osd

---

## 4. Reach

**Question:** what can it read, change, run and send with the default settings?

**Look for**

- **Files:** only the project folder, or anything your user account can open?
- **Commands:** does it ask before it runs one? What is the default mode called?
- **Network:** where does your code or text go? Is usage tracking on by default?
- **Isolation:** container, virtual machine, or straight on your computer?
- **Secrets:** does it read `.env` files, tokens or your shell environment?

**How to read it:** a tool that asks first is a different risk from one that can be told to ask. Report the default, then the exact setting that makes it safer.

**Examples of defaults**

- goose: "`Autonomous Mode` is applied by default." In that mode it changes and deletes files without approval. You can switch it to manual approval.
  Source: https://github.com/aaif-goose/goose/blob/main/documentation/docs/guides/managing-tools/goose-permissions.md
- OpenCode: the default policy allows paths outside the project without asking. This rule makes it ask:
  `{ "action": "external_directory", "resource": "*", "effect": "ask" }`
  Source: https://opencode.ai/docs/permissions
- OpenHands: without a sandbox, "the agent will have full access to your filesystem". The same page shows how to run it in Docker.
  Source: https://github.com/OpenHands/OpenHands/blob/main/README.md
- Onlook: usage tracking is on in the official download and can be turned off in Settings.
  Source: https://github.com/onlook-dev/onlook/blob/main/README.md

---

## 5. Care

**Question:** who fixes it when it breaks?

**Look for**

- Who owns it: a company, a foundation or one person. What does the owner sell?
- Commits and authors in the last 90 days, and the share of the busiest author. The script counts these and leaves out accounts named as bots.
- Words such as "legacy", "community-maintained", "new home" or "archived".
- How security problems are reported: a `SECURITY.md` and past fixes.
- The way out: can you export your data and go back in a day?

**How to read it**

- One person with most of the commits is a risk even when the project is busy.
- One company as owner is a different risk: it can change the plan or the licence of new versions.
- Commits made by agents or merged in bulk can make a project look larger than its team. Read the author names before you quote a number.
- A change of owner is not bad by itself. Find out who reviews changes now.

**Examples**

- PR-Agent calls itself "a community-maintained legacy project of Qodo" and says it is not Qodo's main product.
  Source: https://github.com/The-PR-Agent/pr-agent/blob/main/README.md
- goose is now part of the Agentic AI Foundation at the Linux Foundation.
  Source: https://github.com/aaif-goose/goose/blob/main/README.md
