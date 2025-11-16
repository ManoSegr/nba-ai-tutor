"""
New endpoints to add to main.py
Add these after the existing /api/games/today endpoint
"""

@app.get("/api/games/{game_id}/top-projections")
async def get_top_projections_for_game(game_id: str):
    """
    Get top 2-3 projections for a game (combined from both teams)
    Returns projections with highest confidence ratings
    """
    try:
        # Get today's games
        todays_games = nba_service.get_todays_games()
        
        # Find the specific game
        game = None
        for g in todays_games:
            if str(g.get('game_id', '')) == game_id or g.get('home_team_name', '') == game_id:
                game = g
                break
        
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        
        # Get key players from both teams
        home_players = game.get('home_key_players', [])[:3]  # Top 3 from home
        away_players = game.get('away_key_players', [])[:3]  # Top 3 from away
        
        all_players = home_players + away_players
        
        # Fetch projections for all players
        projections = []
        for player_name in all_players:
            try:
                # Get projection for points (most common)
                player = nba_service.find_player(player_name)
                if not player:
                    continue
                
                recent_games = nba_service.get_player_game_log(player['id'], last_n_games=10)
                if not recent_games:
                    continue
                
                # Calculate quick projection (simplified for preview)
                averages = nba_service.calculate_player_averages(recent_games)
                advanced_stats = nba_service.calculate_advanced_player_stats(recent_games, player['id'])
                
                # Quick projection calculation
                line = round(averages['ppg'], 1)
                
                # Simple confidence based on consistency
                consistency = advanced_stats.get('consistency_rating', 'Medium')
                if consistency == 'High':
                    confidence = 'High'
                elif consistency == 'Low':
                    confidence = 'Moderate'
                else:
                    confidence = 'Moderate'
                
                projections.append({
                    'player_name': player_name,
                    'team': 'home' if player_name in home_players else 'away',
                    'stat_type': 'Points',
                    'line': line,
                    'confidence_level': confidence,
                    'player_id': str(player['id'])
                })
            except Exception as e:
                print(f"[WARNING] Error getting projection for {player_name}: {e}")
                continue
        
        # Sort by confidence (High > Moderate > Low)
        confidence_order = {'Very High': 4, 'High': 3, 'Moderate': 2, 'Moderate-Low': 1, 'Low': 0}
        projections.sort(key=lambda x: confidence_order.get(x['confidence_level'], 0), reverse=True)
        
        # Return top 2-3
        return {
            'game': {
                'game_id': game.get('game_id'),
                'home_team': game.get('home_team_name'),
                'away_team': game.get('away_team_name'),
                'time': game.get('game_time'),
                'date': game.get('game_date')
            },
            'top_projections': projections[:3]  # Top 3
        }
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error getting top projections: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/games/{game_id}/roster")
async def get_game_roster(game_id: str):
    """
    Get roster for a game (both teams) with injury status
    """
    try:
        # Get today's games
        todays_games = nba_service.get_todays_games()
        
        # Find the specific game
        game = None
        for g in todays_games:
            if str(g.get('game_id', '')) == game_id or g.get('home_team_name', '') == game_id:
                game = g
                break
        
        if not game:
            raise HTTPException(status_code=404, detail="Game not found")
        
        home_team_name = game.get('home_team_name', '')
        away_team_name = game.get('away_team_name', '')
        
        # Get key players from both teams
        home_players = game.get('home_key_players', [])
        away_players = game.get('away_key_players', [])
        
        # Get injury status for all players
        roster = {
            'home_team': {
                'team_name': home_team_name,
                'players': []
            },
            'away_team': {
                'team_name': away_team_name,
                'players': []
            }
        }
        
        # Process home players
        for player_name in home_players:
            try:
                player = nba_service.find_player(player_name)
                if not player:
                    continue
                
                player_info = nba_service.get_player_info(player['id'])
                # Get injury status using player_id and player_name
                injury = injury_service.get_player_injury_status(player['id'], player_name)
                
                roster['home_team']['players'].append({
                    'name': player_name,
                    'id': str(player['id']),
                    'position': player_info.get('position', 'N/A') if player_info else 'N/A',
                    'injury_status': injury_service.get_injury_badge(injury) if injury else None
                })
            except Exception as e:
                print(f"[WARNING] Error processing home player {player_name}: {e}")
                continue
        
        # Process away players
        for player_name in away_players:
            try:
                player = nba_service.find_player(player_name)
                if not player:
                    continue
                
                player_info = nba_service.get_player_info(player['id'])
                # Get injury status using player_id and player_name
                injury = injury_service.get_player_injury_status(player['id'], player_name)
                
                roster['away_team']['players'].append({
                    'name': player_name,
                    'id': str(player['id']),
                    'position': player_info.get('position', 'N/A') if player_info else 'N/A',
                    'injury_status': injury_service.get_injury_badge(injury) if injury else None
                })
            except Exception as e:
                print(f"[WARNING] Error processing away player {player_name}: {e}")
                continue
        
        return roster
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"[ERROR] Error getting roster: {e}")
        raise HTTPException(status_code=500, detail=str(e))

