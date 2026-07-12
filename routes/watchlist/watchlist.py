"""
routes/watchlist.py — CineLog (feature/watchlist branch)

Endpoints for the watchlist feature.
"""

from flask import Blueprint, jsonify, request
from app import db
from models import WatchlistEntry
from services.watchlist_service import (
    add_to_watchlist, get_watchlist, remove_from_watchlist,
    AlreadyInWatchlistError, NotInWatchlistError
)
from services.collection_service import FilmNotFoundError

watchlist_bp = Blueprint("watchlist", __name__)


@watchlist_bp.route("/<user_id>", methods=["GET"])
def view_watchlist(user_id):
    """GET /watchlist/<user_id> — Return the user's watchlist."""
    films = get_watchlist(user_id)
    return jsonify(films)


@watchlist_bp.route("/<user_id>/add", methods=["POST"])
def add_film(user_id):
    """
    POST /watchlist/<user_id>/add

    Body: { "film_id": "<uuid-string>", "public": true|false (optional, defaults to true) }
    """
    data = request.get_json()
    if not data or "film_id" not in data:
        return jsonify({"error": "film_id is required"}), 400

    try:
        entry = add_to_watchlist(user_id=user_id, film_id=data["film_id"])
        # Set visibility if provided in request, otherwise defaults to True (set in model)
        if "public" in data:
            entry.public = data["public"]
            db.session.commit()
    except FilmNotFoundError as e:
        return jsonify({"error": str(e)}), 404
    except AlreadyInWatchlistError as e:
        return jsonify({"error": str(e)}), 409

    return jsonify(entry.to_dict()), 201


@watchlist_bp.route("/<user_id>/remove", methods=["DELETE"])
def remove_film(user_id):
    """
    DELETE /watchlist/<user_id>/remove

    Body: { "film_id": "<uuid-string>" }
    """
    data = request.get_json()
    if not data or "film_id" not in data:
        return jsonify({"error": "film_id is required"}), 400

    try:
        remove_from_watchlist(user_id=user_id, film_id=data["film_id"])
    except NotInWatchlistError as e:
        return jsonify({"error": str(e)}), 404

    return jsonify({"message": "Film removed from watchlist"}), 200


@watchlist_bp.route("/<user_id>/<film_id>/visibility", methods=["PATCH"])
def update_visibility(user_id, film_id):
    """
    PATCH /watchlist/<user_id>/<film_id>/visibility

    Update the visibility of a watchlist entry.
    Body: { "public": true|false }
    """
    data = request.get_json()
    if not data or "public" not in data:
        return jsonify({"error": "public field is required"}), 400

    entry = WatchlistEntry.query.filter_by(
        user_id=user_id, film_id=film_id
    ).first()

    if entry is None:
        return jsonify({"error": "Film not found in watchlist"}), 404

    entry.public = data["public"]
    db.session.commit()
    return jsonify(entry.to_dict()), 200
