-- POSTHISTORY (edits): for sampled QuestionIds
-- Adds EditTargetType + IsAskerEdit
-- Focus on title/body edits: PostHistoryTypeId IN (4,5)

WITH Q AS (
    SELECT
        p.Id AS QuestionId,
        p.OwnerUserId AS AskerUserId
    FROM Posts p
    WHERE p.Id IN (
        54208564,
        54208565,
        54208566
        -- paste your QuestionId batch here
    )
),
A AS (
    SELECT
        a.Id       AS AnswerId,
        a.ParentId AS QuestionId
    FROM Posts a
    JOIN Q ON Q.QuestionId = a.ParentId
    WHERE a.PostTypeId = 2
),
P AS (
    -- posts we want edits for (questions + answers), always mapped to QuestionId + asker id
    SELECT
        q.QuestionId,
        q.AskerUserId,
        q.QuestionId AS PostId
    FROM Q q

    UNION ALL

    SELECT
        a.QuestionId,
        q.AskerUserId,
        a.AnswerId AS PostId
    FROM A a
    JOIN Q q ON q.QuestionId = a.QuestionId
)

SELECT
    ph.PostId,
    P.QuestionId AS QuestionId,
    CASE
        WHEN ph.PostId = P.QuestionId THEN 'question'
        ELSE 'answer'
    END AS EditTargetType,
    ph.CreationDate,
    ph.PostHistoryTypeId,
    ph.UserId AS EditorUserId,
    CASE
        WHEN ph.UserId = P.AskerUserId THEN 1
        ELSE 0
    END AS IsAskerEdit
FROM PostHistory ph
JOIN P ON P.PostId = ph.PostId
WHERE ph.PostHistoryTypeId IN (4, 5)
ORDER BY P.QuestionId, ph.CreationDate;