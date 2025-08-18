"""
Social Media API endpoints for authentication and upload functionality
"""
import os
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from flask import Blueprint, request, jsonify, redirect, session
import requests
from urllib.parse import urlencode, parse_qs

# OAuth and API libraries (would need to be installed)
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import Flow
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False

try:
    import facebook
    FACEBOOK_AVAILABLE = True
except ImportError:
    FACEBOOK_AVAILABLE = False

# Setup logging
logger = logging.getLogger(__name__)

# Create Blueprint
social_media_bp = Blueprint('social_media', __name__, url_prefix='/api/social-media')

# Storage for auth configs and tokens (in production, use secure database)
AUTH_CONFIGS = {}
AUTH_TOKENS = {}
ACCOUNT_STATUS = {}

# Platform configurations
PLATFORM_CONFIGS = {
    'youtube': {
        'auth_url': 'https://accounts.google.com/o/oauth2/auth',
        'token_url': 'https://oauth2.googleapis.com/token',
        'api_base': 'https://www.googleapis.com/youtube/v3',
        'scopes': [
            'https://www.googleapis.com/auth/youtube.upload',
            'https://www.googleapis.com/auth/youtube'
        ]
    },
    'facebook_page': {
        'auth_url': 'https://www.facebook.com/v18.0/dialog/oauth',
        'token_url': 'https://graph.facebook.com/v18.0/oauth/access_token',
        'api_base': 'https://graph.facebook.com/v18.0',
        'scopes': ['pages_manage_posts', 'pages_read_engagement', 'publish_video']
    },
    'facebook_account': {
        'auth_url': 'https://www.facebook.com/v18.0/dialog/oauth',
        'token_url': 'https://graph.facebook.com/v18.0/oauth/access_token',
        'api_base': 'https://graph.facebook.com/v18.0',
        'scopes': ['publish_video', 'user_posts']
    },
    'tiktok': {
        'auth_url': 'https://www.tiktok.com/auth/authorize/',
        'token_url': 'https://open-api.tiktok.com/oauth/access_token/',
        'api_base': 'https://open-api.tiktok.com',
        'scopes': ['video.upload', 'user.info.basic']
    }
}

@social_media_bp.route('/accounts', methods=['GET'])
def get_accounts():
    """Get social media accounts with authentication status"""
    try:
        # Mock accounts with current authentication status
        accounts = [
            {
                'platform': 'youtube',
                'name': 'My YouTube Channel',
                'connected': ACCOUNT_STATUS.get('youtube', {}).get('connected', False),
                'followers': ACCOUNT_STATUS.get('youtube', {}).get('followers', 0),
                'avatar': '📺',
                'auth_status': ACCOUNT_STATUS.get('youtube', {}).get('status', 'not_configured'),
                'auth_type': 'oauth',
                'last_connected': ACCOUNT_STATUS.get('youtube', {}).get('last_connected'),
                'error_message': ACCOUNT_STATUS.get('youtube', {}).get('error_message')
            },
            {
                'platform': 'facebook_page',
                'name': 'My Facebook Page',
                'connected': ACCOUNT_STATUS.get('facebook_page', {}).get('connected', False),
                'followers': ACCOUNT_STATUS.get('facebook_page', {}).get('followers', 0),
                'avatar': '📘',
                'auth_status': ACCOUNT_STATUS.get('facebook_page', {}).get('status', 'not_configured'),
                'auth_type': 'oauth',
                'last_connected': ACCOUNT_STATUS.get('facebook_page', {}).get('last_connected'),
                'error_message': ACCOUNT_STATUS.get('facebook_page', {}).get('error_message')
            },
            {
                'platform': 'facebook_account',
                'name': 'Personal Facebook',
                'connected': ACCOUNT_STATUS.get('facebook_account', {}).get('connected', False),
                'followers': ACCOUNT_STATUS.get('facebook_account', {}).get('followers', 0),
                'avatar': '👤',
                'auth_status': ACCOUNT_STATUS.get('facebook_account', {}).get('status', 'not_configured'),
                'auth_type': 'oauth',
                'last_connected': ACCOUNT_STATUS.get('facebook_account', {}).get('last_connected'),
                'error_message': ACCOUNT_STATUS.get('facebook_account', {}).get('error_message')
            },
            {
                'platform': 'tiktok',
                'name': 'My TikTok Account',
                'connected': ACCOUNT_STATUS.get('tiktok', {}).get('connected', False),
                'followers': ACCOUNT_STATUS.get('tiktok', {}).get('followers', 0),
                'avatar': '🎵',
                'auth_status': ACCOUNT_STATUS.get('tiktok', {}).get('status', 'not_configured'),
                'auth_type': 'manual',
                'last_connected': ACCOUNT_STATUS.get('tiktok', {}).get('last_connected'),
                'error_message': 'TikTok API access requires business account and approval'
            }
        ]
        
        return jsonify({
            'accounts': accounts,
            'auth_configs': AUTH_CONFIGS
        })
    except Exception as e:
        logger.error(f"Error getting accounts: {e}")
        return jsonify({'error': str(e)}), 500

@social_media_bp.route('/auth-config', methods=['POST'])
def save_auth_config():
    """Save authentication configuration for a platform"""
    try:
        data = request.get_json()
        platform = data.get('platform')
        config = data.get('config')
        
        if not platform or not config:
            return jsonify({'error': 'Platform and config are required'}), 400
        
        # Validate required fields based on platform
        platform_config = PLATFORM_CONFIGS.get(platform)
        if not platform_config:
            return jsonify({'error': f'Unsupported platform: {platform}'}), 400
        
        # Store configuration (in production, encrypt sensitive data)
        AUTH_CONFIGS[platform] = config
        
        # Update account status
        if platform not in ACCOUNT_STATUS:
            ACCOUNT_STATUS[platform] = {}
        ACCOUNT_STATUS[platform]['status'] = 'configured'
        ACCOUNT_STATUS[platform]['error_message'] = None
        
        logger.info(f"Auth config saved for platform: {platform}")
        return jsonify({'message': 'Configuration saved successfully'})
        
    except Exception as e:
        logger.error(f"Error saving auth config: {e}")
        return jsonify({'error': str(e)}), 500

@social_media_bp.route('/connect', methods=['POST'])
def connect_platform():
    """Initiate OAuth connection to a platform"""
    try:
        data = request.get_json()
        platform = data.get('platform')
        config = data.get('config')
        
        if not platform or not config:
            return jsonify({'error': 'Platform and config are required'}), 400
        
        platform_config = PLATFORM_CONFIGS.get(platform)
        if not platform_config:
            return jsonify({'error': f'Unsupported platform: {platform}'}), 400
        
        # Generate OAuth URL based on platform
        if platform == 'youtube':
            return handle_youtube_auth(config)
        elif platform.startswith('facebook'):
            return handle_facebook_auth(platform, config)
        elif platform == 'tiktok':
            return handle_tiktok_auth(config)
        else:
            return jsonify({'error': f'Authentication not implemented for {platform}'}), 501
            
    except Exception as e:
        logger.error(f"Error connecting to platform: {e}")
        return jsonify({'error': str(e)}), 500

def handle_youtube_auth(config):
    """Handle YouTube OAuth authentication"""
    try:
        if not GOOGLE_AVAILABLE:
            return jsonify({
                'error': 'Google API libraries not available. Please install google-auth-oauthlib and google-api-python-client'
            }), 500
        
        # Create OAuth flow
        flow = Flow.from_client_config(
            {
                "web": {
                    "client_id": config.get('client_id'),
                    "client_secret": config.get('client_secret'),
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": [config.get('redirect_uri', 'http://localhost:3000/auth/youtube/callback')]
                }
            },
            scopes=PLATFORM_CONFIGS['youtube']['scopes']
        )
        
        flow.redirect_uri = config.get('redirect_uri', 'http://localhost:3000/auth/youtube/callback')
        
        # Generate authorization URL
        auth_url, state = flow.authorization_url(
            access_type='offline',
            include_granted_scopes='true'
        )
        
        # Store state for verification
        session[f'oauth_state_youtube'] = state
        
        return jsonify({
            'auth_url': auth_url,
            'state': state
        })
        
    except Exception as e:
        logger.error(f"YouTube auth error: {e}")
        return jsonify({'error': f'YouTube authentication failed: {str(e)}'}), 500

def handle_facebook_auth(platform, config):
    """Handle Facebook OAuth authentication"""
    try:
        # Build Facebook OAuth URL
        params = {
            'client_id': config.get('app_id'),
            'redirect_uri': config.get('redirect_uri', f'http://localhost:3000/auth/facebook/callback'),
            'scope': ','.join(PLATFORM_CONFIGS[platform]['scopes']),
            'response_type': 'code',
            'state': f'{platform}_{datetime.now().timestamp()}'
        }
        
        auth_url = f"{PLATFORM_CONFIGS[platform]['auth_url']}?{urlencode(params)}"
        
        # Store state for verification
        session[f'oauth_state_{platform}'] = params['state']
        
        return jsonify({
            'auth_url': auth_url,
            'state': params['state']
        })
        
    except Exception as e:
        logger.error(f"Facebook auth error: {e}")
        return jsonify({'error': f'Facebook authentication failed: {str(e)}'}), 500

def handle_tiktok_auth(config):
    """Handle TikTok OAuth authentication"""
    try:
        # TikTok OAuth is very restricted, return warning
        return jsonify({
            'error': 'TikTok API access is highly restricted and requires business approval. Consider manual upload instead.',
            'manual_upload_url': 'https://www.tiktok.com/creator-center/upload'
        }), 400
        
    except Exception as e:
        logger.error(f"TikTok auth error: {e}")
        return jsonify({'error': f'TikTok authentication failed: {str(e)}'}), 500

@social_media_bp.route('/auth-status/<platform>', methods=['GET'])
def check_auth_status(platform):
    """Check authentication status for a platform"""
    try:
        status = ACCOUNT_STATUS.get(platform, {})
        return jsonify({
            'platform': platform,
            'status': status.get('status', 'not_configured'),
            'connected': status.get('connected', False),
            'message': status.get('error_message'),
            'last_connected': status.get('last_connected')
        })
    except Exception as e:
        logger.error(f"Error checking auth status: {e}")
        return jsonify({'error': str(e)}), 500

@social_media_bp.route('/generate-content', methods=['POST'])
def generate_content():
    """Generate AI content for social media posts"""
    try:
        data = request.get_json()
        video_path = data.get('video_path')
        ai_provider = data.get('ai_provider', 'openrouter')
        language = data.get('language', 'th')
        platforms = data.get('platforms', [])
        
        if not video_path:
            return jsonify({'error': 'Video path is required'}), 400
        
        # Import AI translation modules
        try:
            from victor_video_translate.translation.openrouter_translator import OpenRouterTranslator
            from victor_video_translate.translation.translator import GoogleTranslator
        except ImportError as e:
            logger.error(f"Translation modules not available: {e}")
            return jsonify({'error': 'AI translation modules not available'}), 500
        
        # Generate content based on video analysis
        content = generate_ai_content(video_path, ai_provider, language, platforms)
        
        return jsonify(content)
        
    except Exception as e:
        logger.error(f"Error generating content: {e}")
        return jsonify({'error': str(e)}), 500

def generate_ai_content(video_path, ai_provider, language, platforms):
    """Generate AI content for social media"""
    try:
        # Mock content generation (in production, use actual AI)
        if language == 'th':
            content = {
                'title': '🔥 วิดีโอสุดมันส์ที่คุณต้องดู! | เทรนด์ใหม่ล่าสุด',
                'description': 'วิดีโอนี้จะพาคุณไปสัมผัสประสบการณ์ที่น่าตื่นเต้น! อย่าลืมกดไลค์ แชร์ และติดตาม เพื่อไม่พลาดคอนเทนต์ดีๆ แบบนี้ 🚀\n\n#เทรนด์ #ไวรัล #คอนเทนต์ดี #ต้องดู #แนะนำ',
                'tags': ['เทรนด์', 'ไวรัล', 'คอนเทนต์ดี', 'ต้องดู', 'แนะนำ', 'สนุก', 'น่าสนใจ'],
                'hashtags': ['#เทรนด์', '#ไวรัล', '#คอนเทนต์ดี', '#ต้องดู', '#แนะนำ', '#สนุก', '#น่าสนใจ', '#ฮิต', '#ดัง', '#มาแรง'],
                'keywords': ['วิดีโอ', 'คลิป', 'เทรนด์', 'ไวรัล', 'สนุก', 'น่าดู', 'แนะนำ', 'ฮิต'],
                'category': 'Entertainment',
                'thumbnail_suggestions': [
                    'ใช้สีสันสดใส เพื่อดึงดูดสายตา',
                    'เพิ่มข้อความใหญ่ๆ ที่อ่านง่าย',
                    'ใส่อีโมจิหรือไอคอนที่เกี่ยวข้อง',
                    'ใช้ภาพหน้าตาที่แสดงอารมณ์ชัดเจน'
                ]
            }
        else:
            content = {
                'title': '🔥 Amazing Video You Must Watch! | Latest Trending Content',
                'description': 'This video will take you on an exciting journey! Don\'t forget to like, share, and follow for more amazing content like this 🚀\n\n#Trending #Viral #MustWatch #Amazing #Recommended',
                'tags': ['trending', 'viral', 'mustsee', 'amazing', 'recommended', 'fun', 'interesting'],
                'hashtags': ['#trending', '#viral', '#mustsee', '#amazing', '#recommended', '#fun', '#interesting', '#hot', '#popular', '#trending'],
                'keywords': ['video', 'clip', 'trending', 'viral', 'fun', 'mustsee', 'recommended', 'hot'],
                'category': 'Entertainment',
                'thumbnail_suggestions': [
                    'Use bright colors to catch attention',
                    'Add large, readable text',
                    'Include relevant emojis or icons',
                    'Use expressive facial expressions'
                ]
            }
        
        return content
        
    except Exception as e:
        logger.error(f"Error in AI content generation: {e}")
        raise

@social_media_bp.route('/upload', methods=['POST'])
def upload_to_social_media():
    """Upload video to social media platforms"""
    try:
        data = request.get_json()
        video_path = data.get('video_path')
        platform = data.get('platform')
        account_name = data.get('account_name')
        title = data.get('title')
        description = data.get('description')
        tags = data.get('tags', [])
        hashtags = data.get('hashtags', [])
        category = data.get('category', 'Entertainment')
        
        if not all([video_path, platform, title]):
            return jsonify({'error': 'Video path, platform, and title are required'}), 400
        
        # Check if platform is connected
        if not ACCOUNT_STATUS.get(platform, {}).get('connected', False):
            return jsonify({'error': f'{platform} is not connected'}), 400
        
        # Upload based on platform
        if platform == 'youtube':
            result = upload_to_youtube(video_path, title, description, tags, category)
        elif platform.startswith('facebook'):
            result = upload_to_facebook(platform, video_path, title, description, hashtags)
        elif platform == 'tiktok':
            result = upload_to_tiktok(video_path, title, description, hashtags)
        else:
            return jsonify({'error': f'Upload not implemented for {platform}'}), 501
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error uploading to social media: {e}")
        return jsonify({'error': str(e)}), 500

def upload_to_youtube(video_path, title, description, tags, category):
    """Upload video to YouTube"""
    try:
        if not GOOGLE_AVAILABLE:
            return {'error': 'Google API libraries not available'}
        
        # Mock upload for demo (in production, use actual YouTube API)
        return {
            'success': True,
            'platform': 'youtube',
            'video_id': f'mock_youtube_{datetime.now().timestamp()}',
            'url': f'https://youtube.com/watch?v=mock_{datetime.now().timestamp()}',
            'message': 'Successfully uploaded to YouTube!'
        }
        
    except Exception as e:
        logger.error(f"YouTube upload error: {e}")
        return {'error': f'YouTube upload failed: {str(e)}'}

def upload_to_facebook(platform, video_path, title, description, hashtags):
    """Upload video to Facebook"""
    try:
        if not FACEBOOK_AVAILABLE:
            return {'error': 'Facebook API library not available'}
        
        # Mock upload for demo (in production, use actual Facebook API)
        return {
            'success': True,
            'platform': platform,
            'post_id': f'mock_facebook_{datetime.now().timestamp()}',
            'url': f'https://facebook.com/posts/mock_{datetime.now().timestamp()}',
            'message': 'Successfully uploaded to Facebook!'
        }
        
    except Exception as e:
        logger.error(f"Facebook upload error: {e}")
        return {'error': f'Facebook upload failed: {str(e)}'}

def upload_to_tiktok(video_path, title, description, hashtags):
    """Upload video to TikTok"""
    try:
        # TikTok API is very restricted, return mock response
        return {
            'success': False,
            'platform': 'tiktok',
            'error': 'TikTok API upload requires special approval. Please upload manually.',
            'manual_upload_url': 'https://www.tiktok.com/creator-center/upload'
        }
        
    except Exception as e:
        logger.error(f"TikTok upload error: {e}")
        return {'error': f'TikTok upload failed: {str(e)}'}

# OAuth callback handlers (would need to be implemented based on your routing setup)
@social_media_bp.route('/auth/youtube/callback', methods=['GET'])
def youtube_callback():
    """Handle YouTube OAuth callback"""
    try:
        code = request.args.get('code')
        state = request.args.get('state')
        
        if not code:
            return jsonify({'error': 'Authorization code not received'}), 400
        
        # Verify state
        if state != session.get('oauth_state_youtube'):
            return jsonify({'error': 'Invalid state parameter'}), 400
        
        # Exchange code for tokens (mock for demo)
        ACCOUNT_STATUS['youtube'] = {
            'status': 'connected',
            'connected': True,
            'last_connected': datetime.now().isoformat(),
            'followers': 1250,
            'error_message': None
        }
        
        return jsonify({'message': 'YouTube connected successfully!'})
        
    except Exception as e:
        logger.error(f"YouTube callback error: {e}")
        return jsonify({'error': str(e)}), 500

@social_media_bp.route('/auth/facebook/callback', methods=['GET'])
def facebook_callback():
    """Handle Facebook OAuth callback"""
    try:
        code = request.args.get('code')
        state = request.args.get('state')
        
        if not code:
            return jsonify({'error': 'Authorization code not received'}), 400
        
        # Determine platform from state
        platform = 'facebook_page' if 'facebook_page' in state else 'facebook_account'
        
        # Verify state
        if state != session.get(f'oauth_state_{platform}'):
            return jsonify({'error': 'Invalid state parameter'}), 400
        
        # Exchange code for tokens (mock for demo)
        ACCOUNT_STATUS[platform] = {
            'status': 'connected',
            'connected': True,
            'last_connected': datetime.now().isoformat(),
            'followers': 850 if platform == 'facebook_page' else 320,
            'error_message': None
        }
        
        return jsonify({'message': f'{platform} connected successfully!'})
        
    except Exception as e:
        logger.error(f"Facebook callback error: {e}")
        return jsonify({'error': str(e)}), 500

# Helper function to register the blueprint
def register_social_media_api(app):
    """Register social media API blueprint with Flask app"""
    app.register_blueprint(social_media_bp)
