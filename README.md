# Credit Customer Segments – Do they differ in risk?

> [!IMPORTANT]
> **Do not use these four segments to set credit limits. They describe customers, but not their risk.**
> - **Late payment** is 10% to 12.5% in all four segments.
> - **Predicting who pays late from the segment** is no better than guessing (0.50, where 0.50 is guessing and 1.00 is perfect).
> - **Correction:** earlier versions called the segments low-risk and high-risk. The data does not support those names.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/segments-dark.svg">
  <img alt="Late-payment rate by segment: higher education 12.5%, single or separated 12.4%, families with secondary education 11.7%, pensioners 10.2%. The average is 11.8%." src="assets/segments-light.svg">
</picture>

**[Segment check](check_segments.py)** · [Results](outputs/segments.csv) · [Original notebook](notebook/customer-risk-segmentation.Rmd)

## Goal

A lender wants to group its credit card customers and treat each group differently. **Do the groups differ enough in risk to justify different treatment?**

## Context

- **Data:** the public Kaggle set *Credit Card Approval Prediction*: what customers said on the application, and how they paid each month.
- **Size:** 36,457 accounts that appear in both files. They come from only 9,728 different applications, so 91% of accounts share an application with another account.
- **Late payment:** 11.8% of accounts were late at least once.

| Term | What it means here |
|---|---|
| **Late** | At least one month with a payment 30 or more days late |
| **Segment** | A group of customers with similar applications, found by a computer |
| **Principal components (PCA)** | A few summary scores that replace many fields |
| **K-means** | A method that puts similar customers in the same group |
| **AUC** | Chance that a late account gets a higher risk score than one that is not late |

## Skills

- **Customer segmentation:** grouping customers and describing each group
- **Validation:** testing whether groups differ in the outcome that matters
- **Statistics:** ranges that respect repeated applications
- **Critical review:** correcting my own earlier conclusion

## Tech Stack

![R](https://img.shields.io/badge/R-276DC3?logo=r&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![scikit-learn](https://img.shields.io/badge/scikit--learn-F7931E?logo=scikitlearn&logoColor=white)

## Results

### The four segments

| Segment | Share | Average age | Median income | What stands out | Late |
|---|---|---|---|---|---|
| **Families, secondary education** | 39% | 41 | 157,500 | 99% live with a partner | 11.7% |
| **Higher education, higher income** | 24% | 39 | 207,000 | 85% have a university degree | 12.5% |
| **Single or separated, working** | 20% | 40 | 162,000 | 77% live without a partner, few children | 12.4% |
| **Pensioners** | 17% | 60 | 135,000 | 99% receive a pension | 10.2% |

- **The groups are stable.** Ten other samples give almost the same groups.
- **Their risk is close.** The largest gap is 2.3 percentage points (95% range: 0.7 to 3.9).

### Whether anything predicts late payment

| Method | AUC |
|---|---|
| Guessing | 0.50 |
| The four segments | 0.50 |
| All application fields together | 0.53 |
| Number of months in the data | 0.60 |

### How the length of observation matters

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/late-by-months-dark.svg">
  <img alt="Share of accounts late at least once, by months in the data: 0–6 months 5%, 7–12 months 11%, 13–24 months 13%, 25–36 months 13%, 37–60 months 17%." src="assets/late-by-months-light.svg">
</picture>

An account watched for five years has more chances to be late than one watched for five months. This alone separates accounts better than everything on the application.

## Recommendation

| Area | Recommended action | Business reason |
|---|---|---|
| **Credit limits** | Do not set them by segment | The late-payment rates differ by about 2 percentage points |
| **Communication** | Use the segments to adapt messages | They describe age, family and education well |
| **Risk model** | Build it on payment behaviour and a fixed period | Application fields alone barely predict late payment |
| **Data** | Ask why one application appears in several accounts | 91% of accounts share an application |

---

## Approach

```mermaid
flowchart LR
    A["Applications"] --> C["<b>36,457</b><br/>accounts"]
    B["Monthly<br/>payments"] --> C
    C --> D["PCA and K-means"]
    D --> E["<b>4</b> segments"]
    E --> F["Compare late<br/>payment"]
    C --> G["Predict late<br/>payment"]
    F --> H["Similar risk in<br/>all segments"]
    G --> H
```

### 1. Business understanding

**Goal:** find out whether customer groups deserve different credit treatment.

- A segment is useful to a risk team only if its members pay differently from the others.

### 2. Data understanding

- Found that 36,457 accounts come from 9,728 different applications.
- Found that one month of history and five years of history count the same in the original notebook.
- Found that pensioners have a placeholder value for time in employment (365,243 days).

### 3. Data preparation

- Joined the two files on the customer number.
- Turned each category into its own column and put all 46 columns on the same scale.
- Defined late as at least one month with a payment 30 or more days late.

### 4. Modelling

- Built three summary scores with PCA and four groups with K-means, as in the original notebook.
- Tested late payment in each group by resampling applications instead of accounts.
- Predicted late payment, with the same application never in both training and test data.

### 5. Evaluation

- **Are the segments stable? Yes.** Other samples give almost the same groups (agreement 0.99 out of 1).
- **Do they differ in risk? Barely.** Late payment is 10.2% to 12.5%.
- **Do the segments use payment behaviour? Almost not.** The three scores give each payment field a weight of 0.2% or less.
- **Do they summarise the data well? No.** Three scores keep 19% of the variation. With ten scores, the groups change (agreement 0.60).

### 6. Key decisions and trade-offs

| Stage | Decision | Why | Trade-off |
|---|---|---|---|
| Modelling | **Keep the original four segments** | The question is whether they are useful for risk | Other groupings were not searched for |
| Modelling | **Name segments by what customers have in common** | "High risk" was a guess about the result | The names say nothing about payment |
| Evaluation | **Compare late payment in each segment** | A segment is only useful for risk if payment differs | One definition of late |
| Evaluation | **Resample applications, not accounts** | Accounts with the same application are not independent | Wider ranges |

### 7. What changed my mind

- **I called retirees the lowest risk and younger, low-income customers the highest.** Retirees are late slightly less often, but the gap is about 2 percentage points.
- **I described a segment as young, with an average age of 34.** Rebuilding the segments gives an average age of 39 to 41 for the three working segments.
- **I said ten summary scores fed the segments.** The notebook used three. Ten scores keep 42% of the variation, and I had written 45%.
- **I said early repayment is the leading indicator.** The notebook never tested that.

### 8. Limitations

> [!WARNING]
> **Accounts were watched for different lengths of time.** A fair risk comparison needs the same period for every account, which this version does not build.

- **Nothing links an account to a credit limit or a loss,** so the results have no money value.
- **Accounts that share an application may belong to one person.** The data does not say.
- **The income currency and country** are not stated.
- **Rebuilding the segments in Python** may move a few accounts compared with the R notebook. The fit is the same (silhouette 0.415).

## Run it

<details>
<summary>Show the commands</summary>

```bash
pip install pandas scikit-learn
python check_segments.py
python make_charts.py
```

The original notebook needs the two Kaggle files in `data/`, then:

```r
rmarkdown::render("notebook/customer-risk-segmentation.Rmd")
```

</details>

## Structure

<details>
<summary>Show the folders</summary>

```text
credit-risk-segmentation-pca-kmeans/
├── check_segments.py    # rebuilds the segments and tests them
├── make_charts.py
├── data/                # merged_data.csv
├── outputs/             # results used in this README
├── assets/              # charts
└── notebook/            # first version, kept for reference
```

</details>

Course project for *Unsupervised Learning*. The segment check was added later.
