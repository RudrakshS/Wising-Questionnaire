# Instructions

- Following Playwright test failed.
- Explain why, be concise, respect Playwright best practices.
- Provide a snippet of code with the fix, if possible.

# Test info

- Name: e2e_layer0_wizard.spec.ts >> Block A: State Persistence & Input Types >> Integer navigation and state persistence
- Location: tests\e2e_layer0_wizard.spec.ts:170:7

# Error details

```
Test timeout of 120000ms exceeded.
```

```
Tearing down "context" exceeded the test timeout of 120000ms.
```

# Page snapshot

```yaml
- generic [active] [ref=e1]:
  - alert [ref=e2]
  - generic [ref=e3]:
    - generic [ref=e4]:
      - generic [ref=e10]:
        - generic [ref=e11]: W
        - text: Wising
      - generic [ref=e13]: 🇮🇳 India
    - generic [ref=e16]:
      - generic [ref=e17]: Setup
      - generic [ref=e18] [cursor=pointer]:
        - text: Jurisdiction Setup
        - generic [ref=e20]: 1/8
      - generic [ref=e21]: 🇮🇳 India
      - generic [ref=e22] [cursor=pointer]:
        - text: Profile
        - generic [ref=e24]: 0/4
      - generic [ref=e25] [cursor=pointer]:
        - text: Residency Detail
        - generic [ref=e27]: 0/1
      - generic [ref=e28] [cursor=pointer]:
        - text: DTAA / Treaty
        - generic [ref=e30]: 0/1
      - generic [ref=e31] [cursor=pointer]:
        - text: Bank Accounts
        - generic [ref=e33]: 0/9
      - generic [ref=e34] [cursor=pointer]:
        - text: NRO Repatriation
        - generic [ref=e36]: 0/3
      - generic [ref=e37] [cursor=pointer]:
        - text: Property
        - generic [ref=e39]: 0/28
      - generic [ref=e40] [cursor=pointer]:
        - text: Financial Holdings
        - generic [ref=e42]: 0/13
      - generic [ref=e43] [cursor=pointer]:
        - text: Commodities
        - generic [ref=e45]: 0/10
      - generic [ref=e46] [cursor=pointer]:
        - text: Unlisted Equity
        - generic [ref=e48]: 0/10
      - generic [ref=e49] [cursor=pointer]:
        - text: Share Buyback
        - generic [ref=e51]: 0/10
      - generic [ref=e52] [cursor=pointer]:
        - text: Domestic Income
        - generic [ref=e54]: 0/74
      - generic [ref=e55] [cursor=pointer]:
        - text: Other Sources
        - generic [ref=e57]: 0/10
      - generic [ref=e58] [cursor=pointer]:
        - text: Deductions
        - generic [ref=e60]: 0/24
      - generic [ref=e61] [cursor=pointer]:
        - text: Carry-forward Losses
        - generic [ref=e63]: 0/7
      - generic [ref=e64] [cursor=pointer]:
        - text: LRS / Foreign Assets
        - generic [ref=e66]: 0/9
      - generic [ref=e67] [cursor=pointer]:
        - text: Tax Credits
        - generic [ref=e69]: 0/12
      - generic [ref=e70] [cursor=pointer]:
        - text: Surcharge
        - generic [ref=e72]: 0/5
      - button "Need 9% more" [disabled] [ref=e74]
    - generic [ref=e76]:
      - generic [ref=e77]:
        - generic [ref=e78]: Q2/238
        - generic [ref=e79]: Jurisdiction Setup
        - generic [ref=e80]: REQUIRED
      - generic [ref=e81]: How many days were you physically present in India this tax year (Apr 2025???Mar 2026)?
      - generic [ref=e82]:
        - spinbutton [ref=e83]
        - generic [ref=e84]: days
      - generic [ref=e85]:
        - button "← Back" [ref=e86] [cursor=pointer]
        - button "Continue →" [disabled] [ref=e87]
    - generic [ref=e88]:
      - generic [ref=e91]: 1%
      - generic [ref=e92]: 1/96 required
      - generic [ref=e93]: india residency
```