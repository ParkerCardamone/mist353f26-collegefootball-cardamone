SELECT * FROM Conference;
SELECT * FROM Team;
SELECT * FROM Player;
SELECT * From Game;
SELECT * FROM Stadium;
Select * From Roster;

GO

CREATE OR ALTER PROCEDURE procGetAllTeamsByConference
(
    @ConferenceName NVARCHAR(100)
)
AS
BEGIN
    SELECT T.UniversityName, T.TeamName
    FROM Conference C
    INNER JOIN Team T ON C.ConferenceId = T.ConferenceId
    WHERE C.ConferenceName = @ConferenceName;
END;
GO

EXEC procGetAllTeamsByConference @ConferenceName = 'Big Ten';

GO

-- Get all players on a specific roster.
CREATE OR ALTER PROCEDURE procGetAllPlayersByRoster
(
    @RosterId INT
)
AS
BEGIN
    SELECT P.PlayerId, P.PlayerName, P.PlayerDOB,
           T.UniversityName, T.TeamName, R.RosterYear
    FROM Roster R
    INNER JOIN Team T ON R.TeamId = T.TeamId
    INNER JOIN PlayerStats PS ON R.RosterId = PS.RosterId
    INNER JOIN Player P ON PS.PlayerId = P.PlayerId
    WHERE R.RosterId = @RosterId
    ORDER BY P.PlayerName;
END;
GO

-- Replace 1 with the RosterId you want from SELECT * FROM Roster.
EXEC procGetAllPlayersByRoster @RosterId = 22;
GO

