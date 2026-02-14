SELECT TOP 30
    t.TagName,
    t.Count AS QuestionCount
FROM Tags t
ORDER BY t.Count DESC;


---- 
AND (
    p.Tags LIKE '%<python>%'
 OR p.Tags LIKE '%<javascript>%'
 OR p.Tags LIKE '%<java>%'
 OR p.Tags LIKE '%<c#>%'
 OR p.Tags LIKE '%<c++>%'
 OR p.Tags LIKE '%<php>%'
 OR p.Tags LIKE '%<sql>%'
 OR p.Tags LIKE '%<html>%'
 OR p.Tags LIKE '%<css>%'
 OR p.Tags LIKE '%<reactjs>%'
 OR p.Tags LIKE '%<node.js>%'
 OR p.Tags LIKE '%<pandas>%'
)

---
SELECT
    COUNT(*) AS TotalQuestions,
    SUM(CASE
        WHEN p.Tags LIKE '%<python>%'
          OR p.Tags LIKE '%<javascript>%'
          OR p.Tags LIKE '%<java>%'
          OR p.Tags LIKE '%<c#>%'
          OR p.Tags LIKE '%<c++>%'
          OR p.Tags LIKE '%<php>%'
          OR p.Tags LIKE '%<sql>%'
          OR p.Tags LIKE '%<html>%'
          OR p.Tags LIKE '%<css>%'
          OR p.Tags LIKE '%<reactjs>%'
          OR p.Tags LIKE '%<node.js>%'
          OR p.Tags LIKE '%<pandas>%'
        THEN 1 ELSE 0 END) AS CoveredQuestions
FROM Posts p
WHERE p.PostTypeId = 1
  AND p.CreationDate >= '2019-01-01'
  AND p.CreationDate <  '2026-01-01';

-- 7805968 4003643 = 51.28%