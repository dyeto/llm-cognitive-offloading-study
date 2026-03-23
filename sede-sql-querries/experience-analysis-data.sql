WITH Q AS (
    SELECT
        p.CreationDate,
        u.Reputation,
        DATEFROMPARTS(YEAR(p.CreationDate), MONTH(p.CreationDate), 1) AS MonthStart,
        CASE
            WHEN p.CreationDate < '2022-01-01' THEN 'Pre-LLM (2019-2021)'
            WHEN p.CreationDate >= '2023-01-01' THEN 'Post-LLM (2023-2025)'
            ELSE 'Transition (2022)'
        END AS Era
    FROM Posts p
    JOIN Users u ON u.Id = p.OwnerUserId
    WHERE p.PostTypeId = 1
      AND p.OwnerUserId IS NOT NULL
      AND p.CreationDate >= '2019-01-01'
      AND p.CreationDate <  '2026-01-01'
)
SELECT
    Era,
    MonthStart,
    CASE
        WHEN Reputation < 100 THEN 'Novice (<100)'
        WHEN Reputation < 1000 THEN 'Intermediate (100-999)'
        WHEN Reputation < 10000 THEN 'Experienced (1k-9,999)'
        ELSE 'Expert (>=10k)'
    END AS ExperienceGroup,
    COUNT(*) AS QuestionCount
FROM Q
--WHERE Era <> 'Transition (2022)'
GROUP BY Era, MonthStart,
    CASE
        WHEN Reputation < 100 THEN 'Novice (<100)'
        WHEN Reputation < 1000 THEN 'Intermediate (100-999)'
        WHEN Reputation < 10000 THEN 'Experienced (1k-9,999)'
        ELSE 'Expert (>=10k)'
    END
ORDER BY Era, MonthStart, ExperienceGroup;