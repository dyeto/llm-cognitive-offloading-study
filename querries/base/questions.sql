-- QUESTIONS: Full text only for sampled QuestionIds
-- Paste up to ~1000 IDs per batch to avoid timeout

SELECT
    p.Id                AS QuestionId,
    p.CreationDate,
    p.OwnerUserId,
    p.Title,
    p.Body,
    p.Tags,
    p.Score,
    p.ViewCount,
    p.AnswerCount,
    p.CommentCount,
    p.FavoriteCount,
    p.AcceptedAnswerId,
    p.ClosedDate
FROM Posts p
WHERE p.PostTypeId = 1
  AND p.Id IN (
      54208564,
      54208565,
      54208566
      -- paste more IDs here
  )
ORDER BY p.CreationDate;