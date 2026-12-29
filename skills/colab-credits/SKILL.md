---
name: colab-credits
description: >-
  Check remaining Google Colab compute units (credits), current burn rate
  (CU/hour), active sessions, and optionally look up the monthly renewal date
  for the subscription (Colab Pro / Google AI Pro / Ultra). Use when the user
  asks how many Colab credits or compute units they have left, what is burning
  credits, or when their Colab credits renew or expire.
---

# Check Google Colab Compute Units (Credits)

Inspect a user's **Google Colab Compute Unit (CU) balance**, live burn rate,
active sessions, and (optionally) subscription renewal date through the
signed-in browser — without interrupting any running notebooks.

## Rules

- **Read-only:** Never buy compute units, change subscription plans, or
  terminate/disconnect active runtimes unless the user explicitly asks.
- **No credential entry:** If Google asks to sign in or approve access, pause
  and ask the user to complete it directly in the browser pane.

## Step 1: Check Balance, Burn Rate & Active Sessions (Colab)

1. Open any Colab notebook (or `https://colab.research.google.com/` — open a
   blank or existing notebook if needed).
2. Open the **Resources** panel:
   - Click the **RAM/Disk meter** or the runtime dropdown arrow in the top-right
     toolbar → **View resources**.
3. Read and report verbatim:
   - **Plan line** (e.g., `You are subscribed to Google AI Pro.`)
   - **Available balance** (`Available: <N> compute units`)
   - **Live usage rate** (`Usage rate: approximately <R> per hour`)
   - **Active sessions** (`You have <K> active sessions.`)
     - If `K > 0` and the user wants to know *which* notebooks are burning
       units, click **Manage sessions** to list them (do **not** terminate any
       unless explicitly instructed).
4. Estimate remaining runtime when helpful:
   `hours_left = available_cu / burn_rate_cu_per_hour`
   *(Reference rates: standard `L4` ≈ 1.7 CU/hr; `L4 · High-RAM` ≈ 2.7 CU/hr;
   `A100` ≈ 5.4–7.5 CU/hr. Rates vary with High-RAM and demand.)*

## Step 2 (Optional): Check Renewal / Reset Date

Colab's **Resources** panel does **not** display a reset, renewal, or
expiration date directly. When the user asks when credits reset:

1. Navigate to **`https://one.google.com/`** (for Google AI Pro / Ultra plans)
   or **`https://myaccount.google.com/subscriptions`** (for standalone Colab
   Pro / Pro+).
2. Read the next **monthly billing / renewal date** for the matching plan
   (do **not** modify billing or plan settings).
3. Explain the expiration rule clearly:
   - New monthly Compute Units are granted on the **monthly renewal date**.
   - Unused Compute Units expire on a **rolling 90-day basis** from when each
     grant was issued (Pay-As-You-Go top-ups also carry a 90-day expiration).

## Output Format

Report a concise summary:
- **Plan:** `<plan>`
- **Available:** `<N> compute units`
- **Burn rate:** `<R> CU/hr` (`<K>` active session(s))
- **Estimated time remaining** *(if a runtime is currently burning units)*
- **Next renewal date** *(if checked in Step 2)* + brief 90-day rolling
  expiration note
