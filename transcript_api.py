from flask import Flask, request, jsonify
import logging
from youtube_transcript_api import YouTubeTranscriptApi, NoTranscriptFound, VideoUnavailable, TranscriptsDisabled, InvalidVideoId
from datetime import datetime

app = Flask(__name__)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('transcript_api.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@app.route('/get_transcript', methods=['GET'])
def get_transcript():
    """Get transcript for a specific YouTube video by ID or URL."""
    video_id = None # Initialize video_id to None for better scope handling
    try:
        # Extract videoId from parameters
        video_id = request.args.get('videoId')
        
        # Also try with url parameter if videoId is not provided
        if not video_id and request.args.get('url'):
            url = request.args.get('url')
            # Extract video ID from YouTube URL
            if 'youtube.com/watch?v=' in url:
                video_id = url.split('youtube.com/watch?v=')[1].split('&')[0]
            elif 'youtu.be/' in url:
                video_id = url.split('youtu.be/')[1].split('?')[0]
        
        if not video_id:
            logger.error("No video ID or URL provided.")
            return jsonify({
                "error": "No video ID or URL provided. Use 'videoId' or 'url' parameter."
            }), 400
        
        logger.info(f"Attempting to fetch transcript for video ID: {video_id}")
        
        # Fetch transcript using YouTubeTranscriptApi
        transcript_list = YouTubeTranscriptApi.get_transcript(video_id)
        
        # Format the transcript
        full_text = " ".join([item['text'] for item in transcript_list])
        
        logger.info(f"Successfully fetched transcript for video ID: {video_id}")
        # Return simplified output
        return jsonify({
            "videoId": video_id,
            "transcript": full_text
        })
        
    except NoTranscriptFound:
        logger.warning(f"No transcript found for video ID: {video_id}")
        return jsonify({
            "videoId": video_id,
            "error": "No transcript found for this video. It might not have captions or they are not available in the default language."
        }), 404
    except VideoUnavailable:
        logger.error(f"Video unavailable for ID: {video_id}")
        return jsonify({
            "videoId": video_id,
            "error": "The video is unavailable. It might be private, deleted, or age-restricted."
        }), 404
    # Removed specific handling for TooManyRequests as it's causing an ImportError.
    # It will now be caught by the general Exception handler.
    except TranscriptsDisabled:
        logger.warning(f"Transcripts disabled for video ID: {video_id}")
        return jsonify({
            "videoId": video_id,
            "error": "Transcripts are disabled for this video by the uploader."
        }), 403
    except InvalidVideoId:
        logger.error(f"Invalid video ID provided: {video_id}")
        return jsonify({
            "videoId": video_id,
            "error": "The provided video ID is invalid."
        }), 400
    except Exception as e:
        # Catch any other unexpected errors
        error_message = str(e)
        if "no element found: line 1, column 0" in error_message:
            user_error_message = "Could not retrieve transcript. This might be due to an issue with YouTube's response or the video's transcript data."
            logger.error(f"Parsing error (no element found) for video ID: {video_id}. Original error: {error_message}")
        elif "Too many requests" in error_message: # Catch TooManyRequests specifically if it's part of the general exception message
            user_error_message = "Too many requests to YouTube. Please try again later."
            logger.error(f"Too many requests for video ID: {video_id}. Original error: {error_message}")
        else:
            user_error_message = f"An unexpected error occurred: {error_message}. Please check the video ID and try again."
            logger.exception(f"An unexpected error occurred while fetching transcript for video ID: {video_id}")
        
        return jsonify({
            "videoId": video_id,
            "error": user_error_message
        }), 500

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    })

if __name__ == '__main__':
    # When running in a production environment, debug should be False
    # and host might be '0.0.0.0' to be accessible externally.
    app.run(host='0.0.0.0', port=5000, debug=True)
