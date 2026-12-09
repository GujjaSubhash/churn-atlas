-- All fields other than TotalCharges are required by the loader.
SELECT
    COUNT(*) AS customer_rows,
    COUNT(DISTINCT customerID) AS unique_customers,
    COUNT(*) - COUNT(TotalCharges) AS null_total_charges,
    COUNT(CASE WHEN TotalCharges IS NULL AND tenure = 0 THEN 1 END)
        AS null_total_charges_at_zero_tenure,
    COUNT(CASE WHEN TotalCharges IS NULL AND tenure > 0 THEN 1 END)
        AS null_total_charges_at_positive_tenure
FROM customers;

WITH base AS (
    SELECT
        Contract,
        PaymentMethod,
        CASE
            WHEN tenure <= 12 THEN '00-12 months'
            WHEN tenure <= 24 THEN '13-24 months'
            WHEN tenure <= 48 THEN '25-48 months'
            ELSE '49+ months'
        END AS tenure_bucket,
        CASE WHEN Churn = 'Yes' THEN 1 ELSE 0 END AS churned
    FROM customers
),
segments AS (
    SELECT 0 AS position, 'Overall' AS dimension, 'All customers' AS segment, churned
    FROM base
    UNION ALL
    SELECT 1, 'Contract', Contract, churned FROM base
    UNION ALL
    SELECT 2, 'Tenure', tenure_bucket, churned FROM base
    UNION ALL
    SELECT 3, 'Payment method', PaymentMethod, churned FROM base
)
SELECT
    dimension,
    segment,
    COUNT(*) AS customers,
    SUM(churned) AS churned_customers,
    ROUND(100.0 * AVG(churned), 2) AS churn_rate_pct
FROM segments
GROUP BY position, dimension, segment
ORDER BY position, segment;
