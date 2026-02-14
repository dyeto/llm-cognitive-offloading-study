-- COMMENTS (sampled QuestionIds): adds CommentTargetType + IsAskerComment

WITH Q AS (
    SELECT
        p.Id AS QuestionId,
        p.OwnerUserId AS AskerUserId
    FROM Posts p
    WHERE p.Id IN (
        54208564,
        54208565,
        54208566
        -- paste QuestionId batch here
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
    c.Id          AS CommentId,
    P.QuestionId  AS QuestionId,
    c.PostId      AS PostId,
    CASE
        WHEN c.PostId = P.QuestionId THEN 'question'
        ELSE 'answer'
    END AS CommentTargetType,
    c.UserId,
    CASE
        WHEN c.UserId = P.AskerUserId THEN 1
        ELSE 0
    END AS IsAskerComment,
    c.CreationDate,
    c.Text
FROM Comments c
JOIN P ON P.PostId = c.PostId
WHERE c.UserId IS NOT NULL
ORDER BY P.QuestionId, c.CreationDate;