-- CollegeFootballRDBCardamone
-- MIST 353 - Week 15 Class 1
-- Run while connected to CollegeFootballRDBCardamone.
-- This script creates or updates procedures only. It does not drop tables
-- or change any existing records when run.

-- Read: retrieve all teams, optionally filtered by conference.
create or alter procedure dbo.procGetAllTeamsByConference
(
    @ConferenceName nvarchar(100) = null
)
as
begin
    set nocount on;

    select rtrim(C.ConferenceName) as ConferenceName, rtrim(T.TeamName) as TeamName, T.UniversityName, T.TeamId as TeamID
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
go

-- Register a user. The Python API supplies a salted password hash.
create or alter procedure dbo.procRegisterUser
    @FirstName varchar(50), @LastName varchar(50),
    @AppUserEmail varchar(50), @AppUserPassword varchar(200),
    @AppUserRole varchar(50) = 'User', @AppUserID int output
as
begin
    set nocount on;
    insert into dbo.AppUser (UserFName, UserLName, UserEmail, PasswordHash, UserRole)
    values (@FirstName, @LastName, @AppUserEmail, @AppUserPassword, 'User');
    set @AppUserID = scope_identity();
end;
go

-- The API checks the hash privately and never returns it to clients.
create or alter procedure dbo.procAuthenticateUser
    @AppUserEmail varchar(50)
as
begin
    set nocount on;
    select UserId as AppUserID, rtrim(UserFName) as FirstName,
        rtrim(UserLName) as LastName, UserEmail as AppUserEmail,
        rtrim(UserRole) as AppUserRole, PasswordHash
    from dbo.AppUser where UserEmail = @AppUserEmail;
end;
go

create or alter procedure dbo.procAddFavoriteTeam
    @AppUserID int, @TeamID int
as
begin
    set nocount on;
    if not exists (select 1 from dbo.AppUserTeam with (updlock, holdlock)
        where UserId = @AppUserID and TeamId = @TeamID)
        insert into dbo.AppUserTeam (UserId, TeamId) values (@AppUserID, @TeamID);
end;
go

create or alter procedure dbo.procGetFavoriteTeams @AppUserID int
as
begin
    set nocount on;
    select distinct T.TeamId as TeamID, T.UniversityName, rtrim(T.TeamName) as TeamName,
        rtrim(C.ConferenceName) as ConferenceName
    from dbo.AppUserTeam F
    join dbo.Team T on F.TeamId = T.TeamId
    join dbo.Conference C on T.ConferenceId = C.ConferenceId
    where F.UserId = @AppUserID;
end;
go

create or alter procedure dbo.procCreateWeeklyGamesOfInterest
    @WeekStartDate date, @WeeklyGamesOfInterestID int output
as
begin
    set nocount on;
    select @WeeklyGamesOfInterestID = WeeklyGamesOfInterestId
    from dbo.WeeklyGamesOfInterest where WeekStartDate = @WeekStartDate;
    if @WeeklyGamesOfInterestID is null
    begin
        insert into dbo.WeeklyGamesOfInterest (WeekStartDate) values (@WeekStartDate);
        set @WeeklyGamesOfInterestID = scope_identity();
    end
end;
go

create or alter procedure dbo.procAssignGameToWeek
    @WeeklyGamesOfInterestID int, @GameID int
as
begin
    set nocount on;
    if not exists (select 1 from dbo.WeeklyGame
        where WeeklyGamesOfInterestId = @WeeklyGamesOfInterestID and GameId = @GameID)
        insert into dbo.WeeklyGame (WeeklyGamesOfInterestId, GameId)
        values (@WeeklyGamesOfInterestID, @GameID);
end;
go

create or alter procedure dbo.procMakePrediction
    @AppUserID int, @GameID int, @PredictedWinnerTeamID int,
    @PredictedMargin int, @GamePredictionID int output
as
begin
    set nocount on;
    if @PredictedMargin < 0
        throw 50001, 'Predicted margin must be nonnegative.', 1;
    if not exists (select 1 from dbo.Game where GameId = @GameID
        and @PredictedWinnerTeamID in (HomeTeamId, AwayTeamId)
        and HomeScore is null and AwayScore is null
        and (GameDate > convert(date,getdate()) or
            (GameDate = convert(date,getdate()) and GameTime > convert(time,getdate()))))
        throw 50002, 'Choose a participating team in an upcoming game.', 1;

    select top 1 @GamePredictionID = GamePredictionId
    from dbo.GamePrediction where UserId = @AppUserID and GameId = @GameID
    order by PredictionDateTime desc, GamePredictionId desc;
    if @GamePredictionID is null
    begin
        insert into dbo.GamePrediction (UserId, GameId, PredictionDateTime, PredictedWinnerTeamId, PredictedMargin)
        values (@AppUserID, @GameID, getdate(), @PredictedWinnerTeamID, @PredictedMargin);
        set @GamePredictionID = scope_identity();
    end
    else
        update dbo.GamePrediction set PredictedWinnerTeamId = @PredictedWinnerTeamID,
            PredictedMargin = @PredictedMargin, PredictionDateTime = getdate()
        where GamePredictionId = @GamePredictionID;
end;
go

create or alter procedure dbo.procGetWeeklyGamesOfInterest
    @WeekStartDate date = null, @AppUserID int = null
as
begin
    set nocount on;
    if @WeekStartDate is null
        select @WeekStartDate = min(WeekStartDate) from dbo.WeeklyGamesOfInterest
        where WeekStartDate >= dateadd(day,-6,convert(date,getdate()));
    select W.WeekStartDate, G.GameId as GameID, G.GameDate, G.GameTime,
        H.TeamId as HomeTeamID, H.UniversityName as HomeUniversity, rtrim(H.TeamName) as HomeTeam,
        A.TeamId as AwayTeamID, A.UniversityName as AwayUniversity, rtrim(A.TeamName) as AwayTeam,
        rtrim(S.StadiumName) as StadiumName, S.StadiumCity, S.StadiumState,
        G.HomeScore, G.AwayScore, G.WinnerTeamId as WinnerTeamID,
        case when G.HomeScore is null and G.AwayScore is null and
             (G.GameDate > convert(date,getdate()) or
              (G.GameDate = convert(date,getdate()) and G.GameTime > convert(time,getdate())))
             then 'Open' else 'Closed' end as PredictionStatus,
        P.PredictedWinnerTeamId as PredictedWinnerTeamID, P.PredictedMargin, P.PredictionDateTime
    from dbo.WeeklyGamesOfInterest W
    join dbo.WeeklyGame WG on W.WeeklyGamesOfInterestId = WG.WeeklyGamesOfInterestId
    join dbo.Game G on WG.GameId = G.GameId
    join dbo.Team H on G.HomeTeamId = H.TeamId
    join dbo.Team A on G.AwayTeamId = A.TeamId
    left join dbo.Stadium S on G.StadiumId = S.StadiumId
    outer apply (select top 1 * from dbo.GamePrediction
        where GameId = G.GameId and UserId = @AppUserID
        order by PredictionDateTime desc, GamePredictionId desc) P
    where W.WeekStartDate = @WeekStartDate
    order by G.GameDate, G.GameTime;
end;
go

create or alter procedure dbo.procGetGameResults
    @TeamID int = null, @SeasonYear int = null, @WeekStartDate date = null,
    @GameID int = null
as
begin
    set nocount on;
    select G.GameId as GameID, G.GameDate, G.GameTime,
        H.UniversityName as HomeUniversity, rtrim(H.TeamName) as HomeTeam, G.HomeScore,
        A.UniversityName as AwayUniversity, rtrim(A.TeamName) as AwayTeam, G.AwayScore,
        case when G.HomeScore > G.AwayScore then H.UniversityName
             when G.AwayScore > G.HomeScore then A.UniversityName else 'Tie' end as Winner,
        abs(G.HomeScore-G.AwayScore) as WinningMargin,
        rtrim(S.StadiumName) as StadiumName, S.StadiumCity, S.StadiumState
    from dbo.Game G
    join dbo.Team H on G.HomeTeamId = H.TeamId
    join dbo.Team A on G.AwayTeamId = A.TeamId
    left join dbo.Stadium S on G.StadiumId = S.StadiumId
    where G.HomeScore is not null and G.AwayScore is not null
      and (@TeamID is null or @TeamID in (G.HomeTeamId,G.AwayTeamId))
      and (@SeasonYear is null or year(G.GameDate) = @SeasonYear)
      and (@WeekStartDate is null or G.GameDate >= @WeekStartDate and G.GameDate < dateadd(day,7,@WeekStartDate))
      and (@GameID is null or G.GameId = @GameID)
    order by G.GameDate desc, G.GameTime desc;
end;
go

create or alter procedure dbo.procGetTeamSchedule
    @TeamID int, @SeasonYear int = null, @HomeAway varchar(10) = null
as
begin
    set nocount on;
    select G.GameId as GameID, G.GameDate, G.GameTime,
        case when G.HomeTeamId = @TeamID then 'Home' else 'Away' end as HomeAway,
        O.UniversityName as OpponentUniversity, rtrim(O.TeamName) as OpponentTeam,
        rtrim(S.StadiumName) as StadiumName, S.StadiumCity, S.StadiumState,
        case when G.HomeTeamId = @TeamID then G.HomeScore else G.AwayScore end as TeamScore,
        case when G.HomeTeamId = @TeamID then G.AwayScore else G.HomeScore end as OpponentScore,
        case when G.HomeScore is null or G.AwayScore is null then 'Scheduled'
             when G.HomeScore = G.AwayScore then 'Tie'
             when (G.HomeScore > G.AwayScore and G.HomeTeamId = @TeamID) or
                  (G.AwayScore > G.HomeScore and G.AwayTeamId = @TeamID) then 'Win' else 'Loss' end as Result
    from dbo.Game G
    join dbo.Team O on O.TeamId = case when G.HomeTeamId = @TeamID then G.AwayTeamId else G.HomeTeamId end
    left join dbo.Stadium S on G.StadiumId = S.StadiumId
    where @TeamID in (G.HomeTeamId,G.AwayTeamId)
      and (@SeasonYear is null or year(G.GameDate) = @SeasonYear)
      and (@HomeAway is null or @HomeAway = 'Home' and G.HomeTeamId = @TeamID
           or @HomeAway = 'Away' and G.AwayTeamId = @TeamID)
    order by G.GameDate, G.GameTime;
end;
go

create or alter procedure dbo.procGetTeamRoster
    @TeamID int, @RosterYear int = null
as
begin
    set nocount on;
    select T.UniversityName, rtrim(T.TeamName) as TeamName, R.RosterYear,
        P.PlayerId as PlayerID, rtrim(P.PlayerName) as PlayerName,
        (select string_agg(rtrim(PO.PositionName), ', ')
         from dbo.PlayerPosition PP join dbo.Position PO on PP.PositionId = PO.PositionId
         where PP.PlayerId = P.PlayerId) as Positions
    from dbo.Roster R
    join dbo.Team T on R.TeamId = T.TeamId
    join dbo.PlayerStats PS on R.RosterId = PS.RosterId
    join dbo.Player P on PS.PlayerId = P.PlayerId
    where R.TeamId = @TeamID and (@RosterYear is null or R.RosterYear = @RosterYear)
    order by P.PlayerName;
end;
go

create or alter procedure dbo.procGetWeeklyLeaderboard @WeekStartDate date = null
as
begin
    set nocount on;
    if @WeekStartDate is null
        select @WeekStartDate = max(WeekStartDate) from dbo.WeeklyGamesOfInterest
        where WeekStartDate <= convert(date,getdate());
    ;with LatestPredictions as
    (
        select *, row_number() over(partition by UserId,GameId
            order by PredictionDateTime desc,GamePredictionId desc) as RN
        from dbo.GamePrediction
    ), Scores as
    (
        select P.UserId,
            sum(case when P.PredictedWinnerTeamId = case
                when G.HomeScore > G.AwayScore then G.HomeTeamId
                when G.AwayScore > G.HomeScore then G.AwayTeamId
                else null end then 1 else 0 end) as NumberOfCorrectPredictions,
            sum(abs(P.PredictedMargin - abs(G.HomeScore-G.AwayScore))) as TotalDifferenceFromPredictedMargins
        from LatestPredictions P
        join dbo.Game G on P.GameId = G.GameId
        join dbo.WeeklyGame WG on G.GameId = WG.GameId
        join dbo.WeeklyGamesOfInterest W on WG.WeeklyGamesOfInterestId = W.WeeklyGamesOfInterestId
        where W.WeekStartDate = @WeekStartDate and P.RN = 1
          and G.HomeScore is not null and G.AwayScore is not null
          and P.PredictedWinnerTeamId is not null
        group by P.UserId
    )
    select rank() over(order by S.NumberOfCorrectPredictions desc,
        S.TotalDifferenceFromPredictedMargins asc) as LeaderboardRank,
        U.UserId as AppUserID, rtrim(U.UserFName) as FirstName, rtrim(U.UserLName) as LastName,
        S.NumberOfCorrectPredictions, S.TotalDifferenceFromPredictedMargins
    from Scores S join dbo.AppUser U on S.UserId = U.UserId
    order by LeaderboardRank, AppUserID;
end;
go
select name as ProcedureName from sys.procedures where name like 'proc%' order by name;
select object_id('dbo.WeeklyGamesOfInterest') as WeeklyTable, object_id('dbo.WeeklyGame') as GameTable, col_length('dbo.GamePrediction','PredictedWinnerTeamId') as PredictionColumn, col_length('dbo.AppUser','PasswordHash') as PasswordColumn;
