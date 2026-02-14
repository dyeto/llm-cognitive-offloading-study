-- Question metadata for ONE MONTH (safe for SEDE)
DECLARE @START_DATE DATETIME = '{{START_DATE}}';
DECLARE @END_DATE   DATETIME = '{{END_DATE}}';

SELECT
    p.Id            AS QuestionId,
    p.CreationDate,
    p.OwnerUserId,

    u.Reputation,
    u.CreationDate  AS UserCreationDate,

    p.Tags,
    p.Score,
    p.ViewCount,
    p.AnswerCount,
    p.CommentCount,
    p.FavoriteCount,
    p.AcceptedAnswerId,
    p.ClosedDate

FROM Posts p
JOIN Users u ON u.Id = p.OwnerUserId

WHERE p.PostTypeId = 1
  AND p.OwnerUserId IS NOT NULL
  AND p.CreationDate >= @START_DATE
  AND p.CreationDate <  @END_DATE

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

ORDER BY p.CreationDate;