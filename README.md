# TodoList - Advanced Flask Task Management System

A feature-rich, modern task management web application built with Flask and SQLAlchemy. This application provides comprehensive task organization with support for priorities, categories, tags, subtasks, recurring tasks, file attachments, and more.

## Features

### Core Functionality
- ✅ **CRUD Operations** - Create, Read, Update, and Delete tasks
- 🔄 **Recurring Tasks** - Support for daily, weekly, and monthly recurring tasks
- 📁 **Categories** - Organize tasks by custom categories
- 🏷️ **Tags System** - Label tasks with colorful tags for better organization
- 📌 **Priorities** - Set task priority levels (Low, Medium, High)
- 📅 **Due Dates** - Schedule tasks with due date tracking
- ⏰ **Reminders** - Set custom reminder times for tasks
- 📎 **File Attachments** - Attach files to tasks (up to 16MB)

### Advanced Features
- 🔍 **Search & Filter** - Search tasks by title/description and filter by category, priority, or tags
- 📊 **Analytics** - View task statistics, completion rates, and category breakdowns
- 🗂️ **Subtasks** - Break down complex tasks into manageable subtasks
- 📦 **Archiving** - Archive completed tasks for better organization
- 🔔 **Notifications** - Get alerts for overdue tasks and upcoming reminders
- ⏱️ **Time Tracking** - Track estimated vs. actual time spent on tasks
- 📤 **Export/Import** - Export tasks to JSON/CSV and import from JSON
- 🎯 **Bulk Operations** - Complete or delete multiple tasks at once
- 🔀 **Drag & Drop Reordering** - Reorder tasks with custom sorting

## Technology Stack

- **Backend**: Flask 3.0.0
- **Database**: SQLite with Flask-SQLAlchemy 3.1.1
- **Frontend**: HTML, CSS, JavaScript (Vanilla)
- **Security**: Werkzeug 3.0.1 for secure file handling

## Installation

### Prerequisites
- Python 3.8 or higher
- pip (Python package installer)

### Setup Instructions

1. **Clone or download the project**
   ```bash
   cd "c:\Final flask projects\TodoList"
   ```

2. **Create a virtual environment** (recommended)
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   - Windows:
     ```bash
     venv\Scripts\activate
     ```
   - macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Run the application**
   ```bash
   python app.py
   ```

6. **Access the application**
   - Open your browser and navigate to: `http://localhost:5008`

## Project Structure

```
TodoList/
├── app.py                 # Main Flask application with API routes
├── requirements.txt       # Python dependencies
├── instance/             # Database files (auto-generated)
│   └── todos.db          # SQLite database
├── templates/            # HTML templates
│   ├── index.html        # Main application interface
│   └── test.html         # Test/demo page
├── static/               # Static assets
│   └── js/
│       └── app.js        # Frontend JavaScript
└── uploads/              # File attachments storage
```

## Database Models

### Todo
Main task model with the following fields:
- `id`, `title`, `description`, `completed`, `priority`
- `due_date`, `created_at`, `category`, `order`
- `reminder_time`, `is_archived`, `estimated_time`, `actual_time`
- `parent_id` (for subtasks), `recurring_pattern`

### Tag
Tag system for task organization:
- `id`, `name`, `color` (hex color code)

### Attachment
File attachment support:
- `id`, `filename`, `original_filename`, `file_path`, `uploaded_at`, `todo_id`

## API Endpoints

### Tasks
- `GET /api/todos` - Get all tasks
- `POST /api/todos` - Create a new task
- `PUT /api/todos/<id>` - Update a task
- `DELETE /api/todos/<id>` - Delete a task
- `POST /api/todos/<id>/toggle` - Toggle task completion
- `POST /api/todos/<id>/archive` - Archive/unarchive a task

### Subtasks
- `GET /api/todos/<id>/subtasks` - Get subtasks for a task
- `POST /api/todos/<id>/subtasks` - Create a subtask

### Tags
- `GET /api/tags` - Get all tags
- `POST /api/tags` - Create a new tag

### Search & Filter
- `GET /api/todos/search?q=<query>&category=<cat>&priority=<pri>&tag_id=<id>`

### Bulk Operations
- `POST /api/todos/bulk-delete` - Delete multiple tasks
- `POST /api/todos/bulk-complete` - Mark multiple tasks as complete
- `POST /api/todos/clear-completed` - Remove all completed tasks
- `POST /api/todos/reorder` - Reorder tasks

### Analytics
- `GET /api/stats` - Get task statistics
- `GET /api/analytics` - Get detailed analytics

### Notifications
- `GET /api/notifications/check` - Check for upcoming and overdue tasks
- `GET /api/notifications/overdue` - Get overdue tasks

### Export/Import
- `GET /api/export?format=json|csv` - Export tasks
- `POST /api/import` - Import tasks from JSON

## Configuration

You can customize the following settings in `app.py`:

```python
app.config['SECRET_KEY'] = 'your-secret-key-here'  # Change for production
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Max file size
```

## Usage Tips

### Creating a Task
1. Click "Add Task" button
2. Fill in task details (title, description, priority, category)
3. Optionally add tags, due date, and reminders
4. Save the task

### Using Recurring Tasks
- Set a recurring pattern (daily/weekly/monthly)
- When you complete the task, a new instance is automatically created

### File Attachments
- Click on a task to view details
- Use the attachment section to upload files (max 16MB)

### Search and Filter
- Use the search bar to find tasks by title or description
- Apply filters for category, priority, or tags
- Combine multiple filters for precise results

### Analytics Dashboard
- View task completion statistics
- See category breakdowns
- Track completion rates by priority
- Monitor daily task creation trends

## Security Considerations

⚠️ **Important for Production Deployment**:

1. Change the `SECRET_KEY` to a strong, random value
2. Use a production-grade database (PostgreSQL/MySQL) instead of SQLite
3. Implement user authentication and authorization
4. Add CSRF protection for forms
5. Enable HTTPS
6. Validate and sanitize all user inputs
7. Implement rate limiting
8. Set up proper error handling and logging

## Database Initialization

The database is automatically created when you first run the application. The `app.py` script includes:

```python
with app.app_context():
    db.create_all()
```

This creates all necessary tables based on the defined models.

## Troubleshooting

### Port Already in Use
If port 5008 is already occupied, change the port in `app.py`:
```python
app.run(debug=True, port=5009)  # Change to any available port
```

### Database Errors
If you encounter database issues, delete the `instance/todos.db` file and restart the application to create a fresh database.

### Upload Errors
Ensure the `uploads/` directory exists and has proper write permissions.

## Future Enhancements

Potential features for future versions:
- User authentication and multi-user support
- Real-time notifications with WebSockets
- Email/SMS reminders
- Team collaboration features
- Mobile app integration
- Calendar view
- Kanban board view
- Integration with third-party services (Google Calendar, Slack, etc.)

## License

This project is open source and available for personal and educational use.

## Support

For issues, questions, or suggestions, please create an issue in the project repository.

---

**Developed with Flask** 🚀
