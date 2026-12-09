-- Each expression uses the current customer's recorded attributes.
WITH customer_features AS (
    SELECT
        c.*,
        CASE
            WHEN tenure <= 12 THEN '00-12 months'
            WHEN tenure <= 24 THEN '13-24 months'
            WHEN tenure <= 48 THEN '25-48 months'
            ELSE '49+ months'
        END AS tenure_bucket,
        -- Count phone, extra lines, internet, and six internet add-ons.
        (PhoneService = 'Yes')
            + (MultipleLines = 'Yes')
            + (InternetService IN ('DSL', 'Fiber optic'))
            + (OnlineSecurity = 'Yes')
            + (OnlineBackup = 'Yes')
            + (DeviceProtection = 'Yes')
            + (TechSupport = 'Yes')
            + (StreamingTV = 'Yes')
            + (StreamingMovies = 'Yes') AS num_subscribed_services,
        TotalCharges / NULLIF(1.0 * tenure, 0) AS avg_monthly_spend,
        CASE
            WHEN TechSupport = 'Yes' OR OnlineSecurity = 'Yes' THEN 1
            ELSE 0
        END AS has_support_services,
        CASE WHEN Contract = 'Month-to-month' THEN 1 ELSE 0 END AS contract_risk
    FROM customers AS c
)
SELECT
    customer_features.*,
    MonthlyCharges / NULLIF(avg_monthly_spend, 0) AS monthly_to_average_ratio
FROM customer_features
ORDER BY customerID;
