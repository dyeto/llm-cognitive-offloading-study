-- ANSWERS: Only for sampled QuestionIds
-- Includes IsAcceptedAnswer flag

SELECT
    a.Id            AS AnswerId,
    a.ParentId      AS QuestionId,
    a.OwnerUserId,
    a.CreationDate,
    a.Body,
    a.Score,
    a.CommentCount,

    CASE
        WHEN q.AcceptedAnswerId = a.Id THEN 1
        ELSE 0
    END AS IsAcceptedAnswer

FROM Posts a
JOIN Posts q ON q.Id = a.ParentId   -- join to parent question

WHERE a.PostTypeId = 2
  AND q.Id IN (
      54208564,
      54208565,
      54208566
      -- paste QuestionId batch here
  )

ORDER BY a.ParentId, a.CreationDate;