-- Run against CollegeFootballRDBCardamone, not master.
-- These additions preserve existing tables, data, and IDs.
-- Do NOT rerun CreateTables.sql (it drops populated tables).

if col_length('dbo.AppUser','PasswordHash') is null
    alter table dbo.AppUser add PasswordHash varchar(200) null;
go

-- The instructor's registration API does not ask for date of birth.
alter table dbo.AppUser alter column UserDOB date null;
go

if col_length('dbo.GamePrediction','PredictedWinnerTeamId') is null
    alter table dbo.GamePrediction add PredictedWinnerTeamId int null
        references dbo.Team(TeamId);
go

if col_length('dbo.Stadium','StadiumCity') is null
    alter table dbo.Stadium add StadiumCity varchar(100) null;
go
if col_length('dbo.Stadium','StadiumState') is null
    alter table dbo.Stadium add StadiumState varchar(50) null;
go

if object_id('dbo.WeeklyGamesOfInterest','U') is null
begin
    create table dbo.WeeklyGamesOfInterest
    (
        WeeklyGamesOfInterestId int identity(1,1) primary key,
        WeekStartDate date not null unique
    );
end;
go

if object_id('dbo.WeeklyGame','U') is null
begin
    create table dbo.WeeklyGame
    (
        WeeklyGamesOfInterestId int not null references dbo.WeeklyGamesOfInterest(WeeklyGamesOfInterestId),
        GameId int not null references dbo.Game(GameId),
        primary key (WeeklyGamesOfInterestId, GameId)
    );
end;
go
