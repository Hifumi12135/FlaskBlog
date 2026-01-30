from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
    request,
    jsonify,
    session
)
from database import db
from models import User, Post, bookmarks
from utils.flash_message import flash_message
from utils.time import current_time_stamp


bookmarks_blueprint = Blueprint(
    "bookmarks", __name__, template_folder="templates"
)


@bookmarks_blueprint.route('/bookmarks', methods=['GET'])
def bookmarks_page():
    if 'username' not in session:
        flash_message('error', 'Please log in to view your bookmarks')
        return redirect(url_for('login.login'))
    
    user = User.query.filter_by(username=session['username']).first()
    if not user:
        flash_message('error', 'User not found')
        return redirect(url_for('index.index'))
    
    # Get bookmarked posts ordered by bookmark time (newest first)
    bookmarked_posts = db.session.query(Post, bookmarks.c.time_stamp).join(
        bookmarks, Post.id == bookmarks.c.post_id
    ).filter(
        bookmarks.c.user_id == user.user_id
    ).order_by(
        bookmarks.c.time_stamp.desc()
    ).all()
    
    # Convert to list of tuples matching the format used in index.html
    posts = []
    for post, bookmark_time in bookmarked_posts:
        posts.append((
            post.id,
            post.title,
            post.tags,
            post.content,
            post.banner,
            post.author,
            post.views,
            post.time_stamp,
            post.last_edit_time_stamp,
            post.category,
            post.url_id,
            post.abstract
        ))
    
    return render_template('bookmarks.html', posts=posts)


@bookmarks_blueprint.route('/bookmark/<int:post_id>', methods=['POST'])
def add_bookmark(post_id):
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Please log in to bookmark posts'})
    
    user = User.query.filter_by(username=session['username']).first()
    post = Post.query.get(post_id)
    
    if not user or not post:
        return jsonify({'success': False, 'message': 'User or post not found'})
    
    # Check if already bookmarked
    existing_bookmark = db.session.query(bookmarks).filter(
        bookmarks.c.user_id == user.user_id,
        bookmarks.c.post_id == post_id
    ).first()
    
    if existing_bookmark:
        return jsonify({'success': False, 'message': 'Post already bookmarked'})
    
    # Add bookmark
    db.session.execute(
        bookmarks.insert().values(
            user_id=user.user_id,
            post_id=post_id,
            time_stamp=current_time_stamp()
        )
    )
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Post bookmarked successfully'})


@bookmarks_blueprint.route('/unbookmark/<int:post_id>', methods=['POST'])
def remove_bookmark(post_id):
    if 'username' not in session:
        return jsonify({'success': False, 'message': 'Please log in to remove bookmarks'})
    
    user = User.query.filter_by(username=session['username']).first()
    
    if not user:
        return jsonify({'success': False, 'message': 'User not found'})
    
    # Remove bookmark
    db.session.execute(
        bookmarks.delete().where(
            bookmarks.c.user_id == user.user_id,
            bookmarks.c.post_id == post_id
        )
    )
    db.session.commit()
    
    return jsonify({'success': True, 'message': 'Bookmark removed successfully'})


@bookmarks_blueprint.route('/is_bookmarked/<int:post_id>', methods=['GET'])
def is_bookmarked(post_id):
    if 'username' not in session:
        return jsonify({'bookmarked': False})
    
    user = User.query.filter_by(username=session['username']).first()
    
    if not user:
        return jsonify({'bookmarked': False})
    
    # Check if bookmarked
    existing_bookmark = db.session.query(bookmarks).filter(
        bookmarks.c.user_id == user.user_id,
        bookmarks.c.post_id == post_id
    ).first()
    
    return jsonify({'bookmarked': existing_bookmark is not None})