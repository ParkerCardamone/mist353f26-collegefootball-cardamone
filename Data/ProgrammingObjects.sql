create or alter procedure dbo.procGetAllTeamsByConference
(
    @ConferenceName nvarchar(100) = null
)
as
begin
    set nocount on;

    select C.ConferenceName, T.TeamName, T.UniversityName
    from dbo.Conference C
    inner join dbo.Team T on C.ConferenceId = T.ConferenceId
    where @ConferenceName is null
        or C.ConferenceName = @ConferenceName
    order by C.ConferenceName, T.UniversityName;
end;
go

-- Create: schedule a game and return its new ID and a message.
create or alter procedure dbo.procScheduleGame
(
    @HomeTeamID int, @AwayTeamID int, @GameDate date,
    @GameStartTime time, @StadiumID int,
    @GameID int output, @Message nvarchar(1000) output
)
as
begin
    set nocount on;

    begin try
        insert into dbo.Game (HomeTeamId, AwayTeamId, GameDate,
            GameTime, StadiumId)
        values (@HomeTeamID, @AwayTeamID, @GameDate,
            @GameStartTime, @StadiumID);

        set @GameID = scope_identity();
        set @Message = 'Game scheduled successfully.';
    end try
    begin catch
        -- Your unique constraint is UQ_GameDateTime.
        if error_number() in (2601, 2627)
        begin
            set @GameID = -1;
            set @Message = 'Game already scheduled for this time.';
        end
        else
        begin
            ;throw;
        end
    end catch
end;
go

-- Update: record the scores for an existing game.
create or alter procedure dbo.procUpdateGameScores
(
    @GameID int, @HomeTeamScore int, @AwayTeamScore int
)
as
begin
    update dbo.Game
    set HomeScore = @HomeTeamScore,
        AwayScore = @AwayTeamScore,
        WinnerTeamId = case
            when @HomeTeamScore > @AwayTeamScore then HomeTeamId
            when @AwayTeamScore > @HomeTeamScore then AwayTeamId
            else null
        end
    where GameId = @GameID;
end;
go

-- Delete: remove a user's favorite team.
-- The instructor calls this AppUserID; your table uses UserId.
create or alter procedure dbo.procRemoveFavoriteTeam
(
    @AppUserID int, @TeamID int
)
as
begin
    delete from dbo.AppUserTeam
    where UserId = @AppUserID and TeamId = @TeamID;
end;
go

-- Retain the existing roster procedure from InsertData.sql.
create or alter procedure dbo.procGetAllPlayersByRoster
(
    @RosterId int
)
as
begin
    set nocount on;
    select P.PlayerId, P.PlayerName, P.PlayerDOB,
           T.UniversityName, T.TeamName, R.RosterYear
    from dbo.Roster R
    inner join dbo.Team T on R.TeamId = T.TeamId
    inner join dbo.PlayerStats PS on R.RosterId = PS.RosterId
    inner join dbo.Player P on PS.PlayerId = P.PlayerId
    where R.RosterId = @RosterId
    order by P.PlayerName;
end;
go

-- Read-only checks after installing the procedures.
select db_name() as DatabaseName;
select name as ProcedureName from sys.procedures
where name in ('procGetAllTeamsByConference', 'procScheduleGame',
    'procUpdateGameScores', 'procRemoveFavoriteTeam',
    'procGetAllPlayersByRoster')
order by name;

exec dbo.procGetAllTeamsByConference;
