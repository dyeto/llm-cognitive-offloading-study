-- USERS: unique users involved in sampled threads
-- (askers + answerers + commenters + editors)

WITH Q AS (
    SELECT
        p.Id AS QuestionId,
        p.OwnerUserId AS UserId
    FROM Posts p
    WHERE p.Id IN (
        54208564,
        54208565,
        54208566
        -- paste your QuestionId batch here
    )
      AND p.OwnerUserId IS NOT NULL
),
A AS (
    SELECT
        a.Id AS AnswerId,
        a.OwnerUserId AS UserId
    FROM Posts a
    JOIN Q ON Q.QuestionId = a.ParentId
    WHERE a.PostTypeId = 2
      AND a.OwnerUserId IS NOT NULL
),
P AS (
    SELECT QuestionId AS PostId FROM Q
    UNION ALL
    SELECT AnswerId   AS PostId FROM A
),
C AS (
    SELECT DISTINCT c.UserId
    FROM Comments c
    JOIN P ON P.PostId = c.PostId
    WHERE c.UserId IS NOT NULL
),
PH AS (
    SELECT DISTINCT ph.UserId
    FROM PostHistory ph
    JOIN P ON P.PostId = ph.PostId
    WHERE ph.UserId IS NOT NULL
      AND ph.PostHistoryTypeId IN (4, 5)
),
UID AS (
    -- UNION (not UNION ALL) guarantees uniqueness
    SELECT UserId FROM Q
    UNION
    SELECT UserId FROM A
    UNION
    SELECT UserId FROM C
    UNION
    SELECT UserId FROM PH
)

SELECT
    u.Id AS UserId,
    u.Reputation,
    u.CreationDate
FROM Users u
JOIN UID ON UID.UserId = u.Id
ORDER BY u.Reputation DESC;