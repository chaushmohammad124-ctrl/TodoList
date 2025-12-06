from flask import Flask, render_template, request, jsonify, redirect, url_for, send_file
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from werkzeug.utils import secure_filename
import json
import csv
import io
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///todos.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create uploads folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

db = SQLAlchemy(app)

# Association table for many-to-many relationship between todos and tags
todo_tags = db.Table('todo_tags',
    db.Column('todo_id', db.Integer, db.ForeignKey('todo.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id'), primary_key=True)
)

class Todo(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    completed = db.Column(db.Boolean, default=False)
    priority = db.Column(db.String(20), default='medium')  # low, medium, high
    due_date = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.now)  # Use local time
    category = db.Column(db.String(50), default='general')
    order = db.Column(db.Integer, default=0)
    reminder_time = db.Column(db.DateTime)
    is_archived = db.Column(db.Boolean, default=False)
    estimated_time = db.Column(db.Integer)  # in minutes
    actual_time = db.Column(db.Integer)  # in minutes
    parent_id = db.Column(db.Integer, db.ForeignKey('todo.id'))
    recurring_pattern = db.Column(db.String(50))  # daily, weekly, monthly
    
    # Relationships
    subtasks = db.relationship('Todo', backref=db.backref('parent', remote_side=[id]), lazy='dynamic')
    tags = db.relationship('Tag', secondary=todo_tags, lazy='subquery', backref=db.backref('todos', lazy=True))
    attachments = db.relationship('Attachment', backref='todo', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'completed': self.completed,
            'priority': self.priority,
            'due_date': self.due_date.isoformat() if self.due_date else None,
            'created_at': self.created_at.isoformat(),
            'category': self.category,
            'order': self.order,
            'reminder_time': self.reminder_time.isoformat() if self.reminder_time else None,
            'is_archived': self.is_archived,
            'estimated_time': self.estimated_time,
            'actual_time': self.actual_time,
            'parent_id': self.parent_id,
            'recurring_pattern': self.recurring_pattern,
            'tags': [tag.to_dict() for tag in self.tags],
            'attachments': [att.to_dict() for att in self.attachments],
            'subtask_count': self.subtasks.count() if not self.parent_id else 0,
            'completed_subtasks': self.subtasks.filter_by(completed=True).count() if not self.parent_id else 0
        }

class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False, unique=True)
    color = db.Column(db.String(7), default='#6366f1')  # Hex color
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'color': self.color
        }

class Attachment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    filename = db.Column(db.String(255), nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    todo_id = db.Column(db.Integer, db.ForeignKey('todo.id'), nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.original_filename,
            'uploaded_at': self.uploaded_at.isoformat()
        }

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/test')
def test():
    return render_template('test.html')

# ============ BASIC TODO CRUD ============

@app.route('/api/todos', methods=['GET'])
def get_todos():
    include_archived = request.args.get('archived', 'false').lower() == 'true'
    
    if include_archived:
        todos = Todo.query.filter_by(parent_id=None).order_by(Todo.order.asc(), Todo.created_at.desc()).all()
    else:
        todos = Todo.query.filter_by(parent_id=None, is_archived=False).order_by(Todo.order.asc(), Todo.created_at.desc()).all()
    
    return jsonify([todo.to_dict() for todo in todos])

@app.route('/api/todos', methods=['POST'])
def create_todo():
    data = request.get_json()
    
    due_date = None
    if data.get('due_date'):
        due_date = datetime.fromisoformat(data['due_date'])
    
    reminder_time = None
    if data.get('reminder_time'):
        reminder_time = datetime.fromisoformat(data['reminder_time'])
    
    # Get the highest order number and add 1
    max_order = db.session.query(db.func.max(Todo.order)).scalar() or 0
    
    todo = Todo(
        title=data['title'],
        description=data.get('description', ''),
        priority=data.get('priority', 'medium'),
        due_date=due_date,
        category=data.get('category', 'general'),
        reminder_time=reminder_time,
        estimated_time=data.get('estimated_time'),
        recurring_pattern=data.get('recurring_pattern'),
        order=max_order + 1
    )
    
    db.session.add(todo)
    db.session.commit()
    
    # Add tags if provided
    if data.get('tag_ids'):
        for tag_id in data['tag_ids']:
            tag = Tag.query.get(tag_id)
            if tag:
                todo.tags.append(tag)
        db.session.commit()
    
    return jsonify(todo.to_dict()), 201

@app.route('/api/todos/<int:todo_id>', methods=['PUT'])
def update_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    data = request.get_json()
    
    if 'title' in data:
        todo.title = data['title']
    if 'description' in data:
        todo.description = data['description']
    if 'completed' in data:
        todo.completed = data['completed']
    if 'priority' in data:
        todo.priority = data['priority']
    if 'category' in data:
        todo.category = data['category']
    if 'due_date' in data:
        todo.due_date = datetime.fromisoformat(data['due_date']) if data['due_date'] else None
    if 'reminder_time' in data:
        todo.reminder_time = datetime.fromisoformat(data['reminder_time']) if data['reminder_time'] else None
    if 'estimated_time' in data:
        todo.estimated_time = data['estimated_time']
    if 'actual_time' in data:
        todo.actual_time = data['actual_time']
    if 'recurring_pattern' in data:
        todo.recurring_pattern = data['recurring_pattern']
    
    # Update tags
    if 'tag_ids' in data:
        todo.tags = []
        for tag_id in data['tag_ids']:
            tag = Tag.query.get(tag_id)
            if tag:
                todo.tags.append(tag)
    
    db.session.commit()
    return jsonify(todo.to_dict())

@app.route('/api/todos/<int:todo_id>', methods=['DELETE'])
def delete_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    db.session.delete(todo)
    db.session.commit()
    return '', 204

@app.route('/api/todos/<int:todo_id>/toggle', methods=['POST'])
def toggle_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    todo.completed = not todo.completed
    
    # If recurring, create next occurrence
    if todo.completed and todo.recurring_pattern:
        create_recurring_task(todo)
    
    db.session.commit()
    return jsonify(todo.to_dict())

# ============ SUBTASKS ============

@app.route('/api/todos/<int:todo_id>/subtasks', methods=['GET'])
def get_subtasks(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    subtasks = todo.subtasks.all()
    return jsonify([subtask.to_dict() for subtask in subtasks])

@app.route('/api/todos/<int:todo_id>/subtasks', methods=['POST'])
def create_subtask(todo_id):
    parent = Todo.query.get_or_404(todo_id)
    data = request.get_json()
    
    subtask = Todo(
        title=data['title'],
        description=data.get('description', ''),
        parent_id=todo_id,
        priority=parent.priority,
        category=parent.category,
        order=parent.subtasks.count()
    )
    
    db.session.add(subtask)
    db.session.commit()
    
    return jsonify(subtask.to_dict()), 201

# ============ TAGS ============

@app.route('/api/tags', methods=['GET'])
def get_tags():
    tags = Tag.query.all()
    return jsonify([tag.to_dict() for tag in tags])

@app.route('/api/tags', methods=['POST'])
def create_tag():
    data = request.get_json()
    
    # Check if tag already exists
    existing_tag = Tag.query.filter_by(name=data['name']).first()
    if existing_tag:
        return jsonify(existing_tag.to_dict()), 200
    
    tag = Tag(
        name=data['name'],
        color=data.get('color', '#6366f1')
    )
    
    db.session.add(tag)
    db.session.commit()
    
    return jsonify(tag.to_dict()), 201

# ============ BULK OPERATIONS ============

@app.route('/api/todos/bulk-delete', methods=['POST'])
def bulk_delete():
    data = request.get_json()
    todo_ids = data.get('ids', [])
    
    Todo.query.filter(Todo.id.in_(todo_ids)).delete(synchronize_session=False)
    db.session.commit()
    
    return jsonify({'success': True, 'deleted': len(todo_ids)})

@app.route('/api/todos/bulk-complete', methods=['POST'])
def bulk_complete():
    data = request.get_json()
    todo_ids = data.get('ids', [])
    completed = data.get('completed', True)
    
    todos = Todo.query.filter(Todo.id.in_(todo_ids)).all()
    for todo in todos:
        todo.completed = completed
    
    db.session.commit()
    
    return jsonify({'success': True, 'updated': len(todos)})

@app.route('/api/todos/clear-completed', methods=['POST'])
def clear_completed():
    completed_todos = Todo.query.filter_by(completed=True, is_archived=False).all()
    count = len(completed_todos)
    
    for todo in completed_todos:
        db.session.delete(todo)
    
    db.session.commit()
    
    return jsonify({'success': True, 'deleted': count})

# ============ SEARCH & FILTER ============

@app.route('/api/todos/search', methods=['GET'])
def search_todos():
    query = request.args.get('q', '')
    category = request.args.get('category')
    priority = request.args.get('priority')
    tag_id = request.args.get('tag_id')
    
    todos_query = Todo.query.filter_by(parent_id=None, is_archived=False)
    
    if query:
        search_filter = f"%{query}%"
        todos_query = todos_query.filter(
            (Todo.title.like(search_filter)) | (Todo.description.like(search_filter))
        )
    
    if category:
        todos_query = todos_query.filter_by(category=category)
    
    if priority:
        todos_query = todos_query.filter_by(priority=priority)
    
    if tag_id:
        tag = Tag.query.get(tag_id)
        if tag:
            todos_query = todos_query.filter(Todo.tags.contains(tag))
    
    todos = todos_query.order_by(Todo.order.asc(), Todo.created_at.desc()).all()
    
    return jsonify([todo.to_dict() for todo in todos])

# ============ REORDER ============

@app.route('/api/todos/reorder', methods=['POST'])
def reorder_todos():
    data = request.get_json()
    order_updates = data.get('order', [])  # List of {id, order}
    
    for item in order_updates:
        todo = Todo.query.get(item['id'])
        if todo:
            todo.order = item['order']
    
    db.session.commit()
    
    return jsonify({'success': True})

# ============ ARCHIVE ============

@app.route('/api/todos/<int:todo_id>/archive', methods=['POST'])
def archive_todo(todo_id):
    todo = Todo.query.get_or_404(todo_id)
    todo.is_archived = not todo.is_archived
    db.session.commit()
    
    return jsonify(todo.to_dict())

# ============ NOTIFICATIONS & ALARMS ============

@app.route('/api/notifications/check', methods=['GET'])
def check_notifications():
    now = datetime.now()  # Use local time instead of UTC
    upcoming_window = now + timedelta(minutes=1)  # Check next 1 minute
    
    # Find tasks with reminders that should trigger now
    due_tasks = Todo.query.filter(
        Todo.completed == False,
        Todo.is_archived == False,
        Todo.reminder_time != None,
        Todo.reminder_time <= upcoming_window  # Reminder time has arrived or is coming
    ).all()
    
    # Find overdue tasks
    overdue_tasks = Todo.query.filter(
        Todo.completed == False,
        Todo.is_archived == False,
        Todo.due_date != None,
        Todo.due_date <= now
    ).all()
    
    return jsonify({
        'upcoming': [task.to_dict() for task in due_tasks],
        'overdue': [task.to_dict() for task in overdue_tasks]
    })


@app.route('/api/notifications/overdue', methods=['GET'])
def get_overdue():
    now = datetime.now()  # Use local time
    
    overdue_tasks = Todo.query.filter(
        Todo.completed == False,
        Todo.is_archived == False,
        Todo.due_date != None,
        Todo.due_date <= now
    ).all()
    
    return jsonify([task.to_dict() for task in overdue_tasks])

# ============ STATISTICS ============

@app.route('/api/stats')
def get_stats():
    total = Todo.query.filter_by(parent_id=None, is_archived=False).count()
    completed = Todo.query.filter_by(parent_id=None, completed=True, is_archived=False).count()
    pending = total - completed
    
    high_priority = Todo.query.filter_by(priority='high', completed=False, is_archived=False, parent_id=None).count()
    medium_priority = Todo.query.filter_by(priority='medium', completed=False, is_archived=False, parent_id=None).count()
    low_priority = Todo.query.filter_by(priority='low', completed=False, is_archived=False, parent_id=None).count()
    
    # Overdue count
    now = datetime.now()  # Use local time
    overdue = Todo.query.filter(
        Todo.completed == False,
        Todo.is_archived == False,
        Todo.due_date != None,
        Todo.due_date <= now
    ).count()
    
    return jsonify({
        'total': total,
        'completed': completed,
        'pending': pending,
        'high_priority': high_priority,
        'medium_priority': medium_priority,
        'low_priority': low_priority,
        'overdue': overdue
    })

@app.route('/api/analytics')
def get_analytics():
    # Category breakdown
    categories = db.session.query(
        Todo.category, 
        db.func.count(Todo.id).label('count')
    ).filter_by(parent_id=None, is_archived=False).group_by(Todo.category).all()
    
    # Completion rate by priority
    priorities = {}
    for priority in ['low', 'medium', 'high']:
        total = Todo.query.filter_by(priority=priority, parent_id=None, is_archived=False).count()
        completed = Todo.query.filter_by(priority=priority, completed=True, parent_id=None, is_archived=False).count()
        priorities[priority] = {
            'total': total,
            'completed': completed,
            'rate': (completed / total * 100) if total > 0 else 0
        }
    
    # Tasks created per day (last 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    daily_tasks = db.session.query(
        db.func.date(Todo.created_at).label('date'),
        db.func.count(Todo.id).label('count')
    ).filter(Todo.created_at >= seven_days_ago).group_by(db.func.date(Todo.created_at)).all()
    
    return jsonify({
        'categories': [{'name': cat[0], 'count': cat[1]} for cat in categories],
        'priorities': priorities,
        'daily_tasks': [{'date': str(day[0]), 'count': day[1]} for day in daily_tasks]
    })

# ============ EXPORT / IMPORT ============

@app.route('/api/export')
def export_todos():
    format_type = request.args.get('format', 'json')
    todos = Todo.query.filter_by(parent_id=None).all()
    
    if format_type == 'json':
        data = [todo.to_dict() for todo in todos]
        return jsonify(data)
    
    elif format_type == 'csv':
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(['Title', 'Description', 'Priority', 'Category', 'Completed', 'Due Date', 'Created At'])
        
        for todo in todos:
            writer.writerow([
                todo.title,
                todo.description,
                todo.priority,
                todo.category,
                'Yes' if todo.completed else 'No',
                todo.due_date.isoformat() if todo.due_date else '',
                todo.created_at.isoformat()
            ])
        
        output.seek(0)
        return jsonify({'csv': output.getvalue()})

@app.route('/api/import', methods=['POST'])
def import_todos():
    data = request.get_json()
    todos_data = data.get('todos', [])
    imported_count = 0
    
    for todo_data in todos_data:
        try:
            due_date = datetime.fromisoformat(todo_data['due_date']) if todo_data.get('due_date') else None
            
            todo = Todo(
                title=todo_data['title'],
                description=todo_data.get('description', ''),
                priority=todo_data.get('priority', 'medium'),
                category=todo_data.get('category', 'general'),
                due_date=due_date,
                completed=todo_data.get('completed', False)
            )
            
            db.session.add(todo)
            imported_count += 1
        except Exception as e:
            continue
    
    db.session.commit()
    
    return jsonify({'success': True, 'imported': imported_count})

# ============ HELPER FUNCTIONS ============

def create_recurring_task(original_task):
    """Create next occurrence of a recurring task"""
    if not original_task.recurring_pattern:
        return
    
    next_due_date = None
    if original_task.due_date:
        if original_task.recurring_pattern == 'daily':
            next_due_date = original_task.due_date + timedelta(days=1)
        elif original_task.recurring_pattern == 'weekly':
            next_due_date = original_task.due_date + timedelta(weeks=1)
        elif original_task.recurring_pattern == 'monthly':
            next_due_date = original_task.due_date + timedelta(days=30)
    
    new_task = Todo(
        title=original_task.title,
        description=original_task.description,
        priority=original_task.priority,
        category=original_task.category,
        due_date=next_due_date,
        recurring_pattern=original_task.recurring_pattern,
        estimated_time=original_task.estimated_time
    )
    
    # Copy tags
    for tag in original_task.tags:
        new_task.tags.append(tag)
    
    db.session.add(new_task)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True, port=5008)