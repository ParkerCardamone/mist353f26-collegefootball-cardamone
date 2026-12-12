"use strict";
const $ = (s, root = document) => root.querySelector(s);
const $$ = (s, root = document) => [...root.querySelectorAll(s)];
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const icons = {
 grid:'<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 star:'<path d="m12 3 2.8 5.7 6.3.9-4.6 4.4 1.1 6.3-5.6-3-5.6 3 1.1-6.3L3 9.6l6.2-.9Z"/>',
 ball:'<path d="M4 20C1 10 10 1 20 4c3 10-6 19-16 16Z"/><path d="m8 16 8-8m-8 3 5 5m-2-8 5 5"/>',
 trophy:'<path d="M7 3h10v7a5 5 0 0 1-10 0Zm5 12v6m-4 0h8M7 5H3v3a4 4 0 0 0 4 4m10-7h4v3a4 4 0 0 1-4 4"/>',
 search:'<circle cx="10.5" cy="10.5" r="6.5"/><path d="m16 16 5 5"/>'
};
const icon = name => `<svg viewBox="0 0 24 24" aria-hidden="true">${icons[name] || icons.ball}</svg>`;
$$('[data-icon]').forEach(el => el.innerHTML = icon(el.dataset.icon));
const state = {teams:null, favorites:new Set(), user:null, page:'teams', search:'', conference:'', request:0, detailRequest:0, team:null, detail:'schedule', register:false, favoritesReady:false};
try { const user = JSON.parse(sessionStorage.getItem('fieldhouse-user')); if (user && Number.isInteger(user.AppUserID) && typeof user.FirstName === 'string') state.user = user; } catch { /* Storage can be disabled. */ }
async function api(path, params = {}, options = {}) {
 const query = new URLSearchParams();
 Object.entries(params).forEach(([k,v]) => { if (v !== '' && v != null) query.set(k,v); });
 let response;
 try { response = await fetch(`/${path}${query.size ? '?' + query : ''}`, {...options, signal:AbortSignal.timeout(30000)}); }
 catch { throw new Error('We couldn’t reach the football database. Please try again in a moment.'); }
 if (!response.ok) {
  const body = await response.json().catch(() => null);
  if (response.status === 401) throw new Error('That email and password don’t match. Please try again.');
  if (response.status >= 500 && response.status !== 503) throw new Error('The request couldn’t be completed. Please try again in a moment.');
  throw new Error(typeof body?.detail === 'string' ? body.detail : 'Please check your information and try again.');
 }
 return response.json();
}
const loading = text => `<div class="loading" role="status"><span class="spinner" aria-hidden="true"></span>${esc(text)}</div>`;
const empty = (title, description, action = '', name = 'ball') => `<div class="empty-state"><div class="empty-icon">${icon(name)}</div><h3>${esc(title)}</h3><p>${esc(description)}</p>${action}</div>`;
const failure = (message, action = 'retry') => `<div class="message-state error-state" role="alert"><p>${esc(message)}</p><button class="button outline" data-action="${action}">Try again</button></div>`;
let toastTimer;
function toast(message) { $('#toast').textContent = message; $('#toast').hidden = false; clearTimeout(toastTimer); toastTimer = setTimeout(() => $('#toast').hidden = true,4500); }
function formatDate(value) {
 if (!value) return 'Date to be announced';
 const date = new Date(String(value).slice(0,10) + 'T12:00:00');
 return Number.isNaN(date.getTime()) ? 'Date to be announced' : date.toLocaleDateString(undefined,{month:'short',day:'numeric',year:'numeric'});
}
function formatTime(value) {
 if (value == null) return '';
 // SQL time may arrive as seconds when pymssql returns a timedelta.
 if (typeof value === 'number') value = `${String(Math.floor(value/3600)).padStart(2,'0')}:${String(Math.floor(value%3600/60)).padStart(2,'0')}`;
 const match = String(value).match(/^(\d{1,2}):(\d{2})/); if (!match) return '';
 const hour = Number(match[1]); return `${hour%12 || 12}:${match[2]} ${hour>=12 ? 'PM' : 'AM'}`;
}
function updateAccount() {
 $('#account-controls').innerHTML = state.user ? `<div class="user-controls"><span class="account-name">Hi, ${esc(state.user.FirstName)}</span><button class="button outline" data-action="signout">Sign out</button></div>` : '<button class="button outline" data-action="signin">Sign in <span aria-hidden="true">↗</span></button>';
 $('#favorite-count').textContent = state.user && state.favoritesReady ? state.favorites.size : '—';
}
async function loadFavorites() {
 if (!state.user) return;
 const id = state.user.AppUserID;
 const rows = await api('get_favorite_teams',{app_user_id:id});
 if (state.user?.AppUserID !== id) return;
 state.favorites = new Set(rows.map(team => Number(team.TeamID))); state.favoritesReady = true; updateAccount();
}
let teamsPromise;
async function ensureTeams() {
 if (!state.teams) {
  if (!teamsPromise) teamsPromise = api('get_all_teams_by_conference').finally(() => teamsPromise = null);
  state.teams = await teamsPromise;
 }
 $('#team-count').textContent = state.teams.length;
 $('#conference-count').textContent = new Set(state.teams.map(t => t.ConferenceName?.trim())).size;
}
const pages = {
 teams:['FIND YOUR SIDE','Explore teams','Big traditions. New favorites. Find the team you’re here for.'],
 favorites:['YOUR OWN HOME FIELD','My teams','Keep your favorite programs close, all season long.'],
 games:['TRUST YOUR GAME-DAY INSTINCTS','This week’s picks','Choose your winners and predict the winning margin before kickoff.'],
 leaderboard:['A LITTLE FRIENDLY COMPETITION','Leaderboard','See who called it best. Correct picks come first; lower margin error breaks ties.']
};
async function renderPage() {
 state.page = Object.hasOwn(pages,location.hash.slice(1)) ? location.hash.slice(1) : 'teams';
 const request = ++state.request;
 $$('.sidebar nav a').forEach(el => { const active = el.dataset.page === state.page; el.classList.toggle('active',active); if (active) el.setAttribute('aria-current','page'); else el.removeAttribute('aria-current'); });
 const [kicker,title,description] = pages[state.page];
 $('#page-kicker').textContent = kicker; $('#page-title').textContent = title; $('#page-description').textContent = description;
 $('#page-content').innerHTML = loading('Getting the field ready…');
 try {
  if (state.page === 'teams' || state.page === 'favorites') {
   if (state.page === 'favorites' && !state.user) { $('#page-content').innerHTML = empty('Your favorites start here','Sign in or create an account to save teams and find their schedules in one place.','<button class="button primary" data-action="signin">Sign in to follow teams</button>','star'); return; }
   await ensureTeams();
   if (state.user && !state.favoritesReady) await loadFavorites();
   if (request !== state.request) return;
   renderTeamBrowser();
  } else renderWeekPage();
 } catch (error) { if (request === state.request) $('#page-content').innerHTML = failure(error.message); }
}
function teamCard(team) {
 const id = Number(team.TeamID), name = team.UniversityName || team.TeamName;
 const initials = String(name).split(/\s+/).slice(0,2).map(w => w[0]).join('').toUpperCase();
 const selected = state.favorites.has(id);
 return `<article class="team-card"><div class="card-body"><div class="card-top"><div class="team-monogram" aria-hidden="true">${esc(initials)}</div><button class="icon-button favorite ${selected ? 'selected' : ''}" data-favorite="${id}" aria-pressed="${selected}" aria-label="${selected ? 'Unfollow' : 'Follow'} ${esc(name)}">${icon('star')}</button></div><span class="conference-pill">${esc(team.ConferenceName)}</span><h3>${esc(name)}</h3><p>${esc(team.TeamName)}</p></div><button class="card-link" data-team="${id}">Schedule & roster <span aria-hidden="true">↗</span></button></article>`;
}
function renderTeamBrowser() {
 if (state.page === 'favorites' && !state.favorites.size) { $('#page-content').innerHTML = empty('Build your home-team lineup','Tap the star on any team to follow it. Your favorites will appear right here.','<a href="#teams" class="button primary">Explore teams ↗</a>','star'); return; }
 const conferences = [...new Set(state.teams.map(t => t.ConferenceName?.trim()).filter(Boolean))].sort();
 $('#page-content').innerHTML = `<div class="toolbar"><label class="search-field"><span class="visually-hidden">Search teams</span>${icon('search')}<input id="team-search" type="search" placeholder="Search for your team…" value="${esc(state.search)}"></label><label><span class="visually-hidden">Conference</span><select id="conference-filter"><option value="">All conferences</option>${conferences.map(c => `<option ${c === state.conference ? 'selected' : ''} value="${esc(c)}">${esc(c)}</option>`).join('')}</select></label></div><p id="result-count" class="result-count" role="status"></p><div id="teams-grid" class="team-grid"></div>`;
 renderTeamResults();
 $('#team-search').addEventListener('input',e => { state.search = e.target.value; renderTeamResults(); });
 $('#conference-filter').addEventListener('change',e => { state.conference = e.target.value; renderTeamResults(); });
}
function renderTeamResults() {
 const teams = state.teams.filter(t => (state.page !== 'favorites' || state.favorites.has(Number(t.TeamID))) && (!state.conference || t.ConferenceName?.trim() === state.conference) && `${t.UniversityName} ${t.TeamName}`.toLowerCase().includes(state.search.trim().toLowerCase()));
 $('#result-count').textContent = `${teams.length} ${teams.length === 1 ? 'team' : 'teams'}${state.search || state.conference ? ' found' : ' · Pick a side. Follow a favorite.'}`;
 $('#teams-grid').innerHTML = teams.length ? teams.map(teamCard).join('') : empty('No teams found','Try a different name or conference.','<button class="button outline" data-action="clear-filters">Clear filters</button>','search');
}
function renderWeekPage() {
 const standings = state.page === 'leaderboard';
 $('#page-content').innerHTML = `<form id="week-filter" class="toolbar"><label>Week starting<input type="date" name="week" aria-describedby="week-help"></label><button type="submit" class="button primary">Show ${standings ? 'standings' : 'games'}</button><button type="button" class="button outline" data-action="reset-week">${standings ? 'Latest week' : 'Current / next week'}</button></form><p id="week-help" class="hint">Leave the date blank for ${standings ? 'the latest week' : 'the current or next available week'}. To browse a past week, choose its start date.</p><div id="week-content"></div>`;
 $('#week-filter').addEventListener('submit',e => { e.preventDefault(); loadWeek(); }); loadWeek();
}
let weekRequest = 0;
async function loadWeek() {
 const target = $('#week-content'); if (!target) return;
 const request = ++weekRequest, page = state.page;
 target.innerHTML = loading('Loading this week…');
 const params = {week_start_date:$('#week-filter [name=week]').value};
 if (page === 'games') params.app_user_id = state.user?.AppUserID;
 try {
  const rows = await api(page === 'leaderboard' ? 'get_weekly_leaderboard' : 'get_weekly_games_of_interest',params);
  if (request !== weekRequest || target !== $('#week-content')) return;
  if (page === 'leaderboard') {
   target.innerHTML = rows.length ? `<div class="table-wrap"><table><caption class="visually-hidden">Weekly prediction leaderboard</caption><thead><tr><th scope="col">Rank</th><th scope="col">Fan</th><th scope="col">Correct picks</th><th scope="col">Total margin error</th></tr></thead><tbody>${rows.map(r => `<tr><td class="rank">${esc(r.LeaderboardRank)}</td><td>${esc(r.FirstName)} ${esc(r.LastName)}${Number(r.AppUserID) === state.user?.AppUserID ? ' <span class="badge">You</span>' : ''}</td><td>${esc(r.NumberOfCorrectPredictions)}</td><td>${esc(r.TotalDifferenceFromPredictedMargins)} points</td></tr>`).join('')}</tbody></table></div>` : empty('The standings are still warming up','Standings appear when fans have made picks and weekly games have final scores. Try another week or explore the teams.','<a class="button primary" href="#teams">Explore teams</a>','trophy');
  } else target.innerHTML = rows.length ? `<div class="game-grid">${rows.map(gameCard).join('')}</div>` : empty('No weekly matchups yet','There are no games assigned to this week. Try another week, or check out team schedules while the next slate gets ready.','<a class="button primary" href="#teams">Browse team schedules</a>');
 } catch (error) { if (request === weekRequest && target === $('#week-content')) target.innerHTML = failure(error.message,'retry-week'); }
}
function gameCard(g) {
 const open = g.PredictionStatus === 'Open', picked = g.PredictedWinnerTeamID != null;
 const pickedName = Number(g.PredictedWinnerTeamID) === Number(g.HomeTeamID) ? g.HomeUniversity : g.AwayUniversity;
 let action = '<p class="hint">Picks are closed for this game.</p>';
 if (open && !state.user) action = '<button class="button primary full-width" data-action="signin">Sign in to make a pick</button>';
 if (open && state.user) action = `<form class="pick-form" data-game="${Number(g.GameID)}"><div class="form-row"><label>Your winner<select name="winner" required><option value="" disabled ${picked ? '' : 'selected'}>Choose a team</option><option value="${Number(g.AwayTeamID)}" ${picked && Number(g.PredictedWinnerTeamID) === Number(g.AwayTeamID) ? 'selected' : ''}>${esc(g.AwayUniversity)}</option><option value="${Number(g.HomeTeamID)}" ${picked && Number(g.PredictedWinnerTeamID) === Number(g.HomeTeamID) ? 'selected' : ''}>${esc(g.HomeUniversity)}</option></select></label><label>Win by (points)<input type="number" name="margin" min="0" max="2147483647" step="1" required placeholder="e.g. 7" value="${picked ? esc(g.PredictedMargin) : ''}"></label></div><p class="form-error" role="alert"></p><button class="button primary full-width" type="submit">${picked ? 'Update pick' : 'Save my pick'}</button></form>`;
 return `<article class="game-card"><div class="game-meta"><span>${esc(formatDate(g.GameDate))}${formatTime(g.GameTime) ? ' · ' + esc(formatTime(g.GameTime)) : ''}</span><span class="badge ${open ? '' : 'closed'}">${open ? 'Picks open' : 'Picks closed'}</span></div><div class="matchup"><div><span><small>AWAY</small>${esc(g.AwayUniversity)}</span><strong>${esc(g.AwayScore ?? '—')}</strong></div><div><span><small>HOME</small>${esc(g.HomeUniversity)}</span><strong>${esc(g.HomeScore ?? '—')}</strong></div></div><p class="venue">${esc(g.StadiumName || 'Venue to be announced')}</p>${picked ? `<p class="saved-pick">Your pick: ${esc(pickedName)} by ${esc(g.PredictedMargin)}</p>` : ''}${action}</article>`;
}
function showAccount() { state.register = false; $('#account-form').reset(); renderAccountForm(); $('#account-dialog').showModal(); }
function renderAccountForm() {
 $('#account-title').textContent = state.register ? 'Find your football people.' : 'Back for game day?';
 $('#account-description').textContent = state.register ? 'Create an account to follow teams and make your picks.' : 'Sign in to follow teams and save your picks.';
 $('#name-fields').hidden = !state.register; $$('#name-fields input').forEach(el => el.required = state.register);
 const password = $('#account-form [name=app_user_password]'); password.minLength = state.register ? 8 : 1; password.autocomplete = state.register ? 'new-password' : 'current-password'; password.placeholder = state.register ? 'At least 8 characters' : 'Your password';
 $('#account-submit').textContent = state.register ? 'Create account' : 'Sign in';
 $('#account-switch-label').textContent = state.register ? 'Already part of the club?' : 'New around here?';
 $('#account-switch').textContent = state.register ? 'Sign in' : 'Create an account'; $('#account-error').textContent = '';
}
$('#account-form').addEventListener('submit',async event => {
 event.preventDefault(); const button = $('#account-submit'); if (button.disabled) return;
 button.disabled = true; $('#account-switch').disabled = true; $('#account-error').textContent = '';
 const form = Object.fromEntries(new FormData(event.target)), registering = state.register;
 form.app_user_email = form.app_user_email.trim(); form.first_name = form.first_name.trim(); form.last_name = form.last_name.trim();
 try {
  if (registering && (!form.first_name || !form.last_name)) throw new Error('Please enter your first and last name.');
  const body = registering ? form : {app_user_email:form.app_user_email,app_user_password:form.app_user_password};
  const result = await api(registering ? 'register_user' : 'authenticate_user',{}, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  state.user = registering ? {...result,FirstName:form.first_name,LastName:form.last_name,AppUserEmail:form.app_user_email} : result;
  try { sessionStorage.setItem('fieldhouse-user',JSON.stringify(state.user)); } catch { /* Session still works without storage. */ }
  state.favorites.clear(); state.favoritesReady = false; $('#account-dialog').close(); event.target.reset(); updateAccount();
  toast(registering ? 'You’re in! Welcome to Fieldhouse.' : `Welcome back, ${state.user.FirstName}.`); await renderPage();
 } catch (error) { $('#account-error').textContent = error.message; }
 finally { button.disabled = false; $('#account-switch').disabled = false; }
});
async function toggleFavorite(button) {
 if (!state.user) return showAccount();
 const teamId = Number(button.dataset.favorite), selected = state.favorites.has(teamId), id = state.user.AppUserID; button.disabled = true;
 try {
  await api(selected ? 'remove_favorite_team' : 'add_favorite_team',{app_user_id:id,team_id:teamId},{method:'POST'});
  if (state.user?.AppUserID !== id) return;
  if (selected) state.favorites.delete(teamId); else state.favorites.add(teamId);
  updateAccount(); button.classList.toggle('selected',!selected); button.setAttribute('aria-pressed',String(!selected));
  const team = state.teams.find(t => Number(t.TeamID) === teamId); button.setAttribute('aria-label',`${selected ? 'Follow' : 'Unfollow'} ${team?.UniversityName || 'team'}`);
  if (state.page === 'favorites') renderTeamBrowser(); toast(selected ? 'Team removed from your favorites.' : 'Team added to your favorites.');
 } catch (error) { toast(error.message); } finally { button.disabled = false; }
}
function showTeam(id) {
 state.team = state.teams.find(t => Number(t.TeamID) === id); if (!state.team) return;
 $('#team-title').textContent = state.team.UniversityName; $('#team-mascot').textContent = state.team.TeamName; $('#team-conference').textContent = state.team.ConferenceName;
 $('#detail-filter').reset(); setDetail('schedule'); $('#team-dialog').showModal();
}
function setDetail(detail) {
 state.detail = detail; $('#venue-filter').hidden = detail === 'roster';
 $$('[data-detail]').forEach(el => { const selected = el.dataset.detail === detail; el.classList.toggle('active',selected); el.setAttribute('aria-pressed',String(selected)); }); loadDetail();
}
async function loadDetail() {
 const request = ++state.detailRequest, detail = state.detail, form = new FormData($('#detail-filter')), params = {team_id:state.team.TeamID};
 if (detail === 'schedule') { params.season_year = form.get('year'); params.home_away = form.get('location'); } else params.roster_year = form.get('year');
 $('#team-content').innerHTML = loading(`Loading ${detail === 'schedule' ? 'games' : 'players'}…`);
 try {
  const rows = await api(detail === 'schedule' ? 'get_team_schedule' : 'get_team_roster',params); if (request !== state.detailRequest) return;
  if (!rows.length) { $('#team-content').innerHTML = empty(detail === 'schedule' ? 'No games found' : 'No players found','There’s no information for these filters. Try another year or clear the filters.','<button class="button outline" data-action="reset-detail">Clear filters</button>'); return; }
  $('#team-content').innerHTML = detail === 'schedule'
   ? `<p class="result-count">${rows.length} games · ${form.get('year') ? esc(form.get('year')) : 'All years'} · Times are shown as recorded by the schedule.</p><div class="table-wrap"><table><caption class="visually-hidden">Team schedule and results</caption><thead><tr><th scope="col">Date</th><th scope="col">Opponent</th><th scope="col">Location</th><th scope="col">Score</th><th scope="col">Result</th></tr></thead><tbody>${rows.map(r => `<tr><td>${esc(formatDate(r.GameDate))}<small>${esc(formatTime(r.GameTime))}</small></td><td><strong>${esc(r.OpponentUniversity)}</strong><small>${esc(r.OpponentTeam)}</small></td><td>${esc(r.HomeAway)}<small>${esc(r.StadiumName || 'Venue TBD')}</small></td><td>${r.TeamScore == null || r.OpponentScore == null ? '—' : esc(r.TeamScore) + ' – ' + esc(r.OpponentScore)}</td><td class="${r.Result === 'Win' ? 'result-win' : r.Result === 'Loss' ? 'result-loss' : ''}">${esc(r.Result)}</td></tr>`).join('')}</tbody></table></div>`
   : `<p class="result-count">${rows.length} roster entries · ${form.get('year') ? esc(form.get('year')) : 'All years'}</p><div class="table-wrap"><table><caption class="visually-hidden">Team player roster</caption><thead><tr><th scope="col">Player</th><th scope="col">Position</th><th scope="col">Year</th></tr></thead><tbody>${rows.map(r => `<tr><td><strong>${esc(r.PlayerName)}</strong></td><td>${esc(r.Positions || 'Not listed')}</td><td>${esc(r.RosterYear)}</td></tr>`).join('')}</tbody></table></div>`;
 } catch (error) { if (request === state.detailRequest) $('#team-content').innerHTML = failure(error.message,'retry-detail'); }
}
$('#detail-filter').addEventListener('submit',e => { e.preventDefault(); loadDetail(); });
document.addEventListener('submit',async event => {
 if (!event.target.matches('.pick-form')) return;
 event.preventDefault(); const form = event.target, button = $('button[type=submit]',form); if (button.disabled || !state.user) return;
 const values = new FormData(form); button.disabled = true; $('.form-error',form).textContent = '';
 try { await api('make_prediction',{app_user_id:state.user.AppUserID,game_id:form.dataset.game,predicted_winner_team_id:values.get('winner'),predicted_margin:values.get('margin')},{method:'POST'}); toast('Pick saved. Let’s see how game day goes!'); loadWeek(); }
 catch (error) { $('.form-error',form).textContent = error.message; } finally { button.disabled = false; }
});
document.addEventListener('click',event => {
 const favorite = event.target.closest('[data-favorite]'); if (favorite) return toggleFavorite(favorite);
 const team = event.target.closest('[data-team]'); if (team) return showTeam(Number(team.dataset.team));
 const detail = event.target.closest('[data-detail]'); if (detail) return setDetail(detail.dataset.detail);
 const action = event.target.closest('[data-action]')?.dataset.action; if (!action) return;
 if (action === 'signin') showAccount();
 if (action === 'close-account') $('#account-dialog').close();
 if (action === 'close-team') $('#team-dialog').close();
 if (action === 'switch-account') { state.register = !state.register; renderAccountForm(); }
 if (action === 'signout') { state.user = null; state.favorites.clear(); state.favoritesReady = false; try { sessionStorage.removeItem('fieldhouse-user'); } catch {} updateAccount(); renderPage(); toast('You’ve signed out. See you next game day.'); }
 if (action === 'clear-filters') { state.search = ''; state.conference = ''; renderTeamBrowser(); }
 if (action === 'retry') renderPage();
 if (action === 'retry-week') loadWeek();
 if (action === 'retry-detail') loadDetail();
 if (action === 'reset-detail') { $('#detail-filter').reset(); loadDetail(); }
 if (action === 'reset-week') { $('#week-filter').reset(); loadWeek(); }
});
window.addEventListener('hashchange',() => { if (location.hash !== '#main') renderPage(); });
updateAccount(); renderPage(); ensureTeams().catch(() => {});
if (state.user) loadFavorites().catch(() => {});
