from sqlmodel import Session, select
from src.database import engine
from src.models.entities import Task, TaskStatus, Priority
from uuid import UUID
from datetime import datetime

def add_task(user_id: str, title: str, description: str = None, priority: str = "medium", deadline: str = None):
    with Session(engine) as session:
        task = Task(
            title=title,
            description=description,
            priority=Priority(priority),
            deadline=datetime.fromisoformat(deadline) if deadline else None,
            user_id=user_id
        )
        session.add(task)
        session.commit()
        session.refresh(task)
        return {"status": "success", "task": task.dict()}

def update_task(user_id: str, task_id: str, title: str = None, description: str = None, priority: str = None):
    with Session(engine) as session:
        statement = select(Task).where(Task.id == UUID(task_id), Task.user_id == user_id)
        task = session.exec(statement).first()
        if not task:
            return {"status": "error", "message": "Task not found"}
        
        if title: task.title = title
        if description: task.description = description
        if priority: task.priority = Priority(priority)
        
        task.updated_at = datetime.utcnow()
        session.add(task)
        session.commit()
        session.refresh(task)
        return {"status": "success", "task": task.dict()}

def complete_task(user_id: str, task_id: str):
    with Session(engine) as session:
        statement = select(Task).where(Task.id == UUID(task_id), Task.user_id == user_id)
        task = session.exec(statement).first()
        if not task:
            return {"status": "error", "message": "Task not found"}
        
        task.status = TaskStatus.COMPLETED
        task.updated_at = datetime.utcnow()
        session.add(task)
        session.commit()
        return {"status": "success", "message": f"Task {task_id} marked as completed"}

def delete_task(user_id: str, task_id: str):
    with Session(engine) as session:
        statement = select(Task).where(Task.id == UUID(task_id), Task.user_id == user_id)
        task = session.exec(statement).first()
        if not task:
            return {"status": "error", "message": "Task not found"}
        
        session.delete(task)
        session.commit()
        return {"status": "success", "message": f"Task {task_id} deleted"}

def list_tasks(user_id: str, status: str = None, priority: str = None):
    with Session(engine) as session:
        statement = select(Task).where(Task.user_id == user_id)
        if status:
            statement = statement.where(Task.status == TaskStatus(status))
        if priority:
            statement = statement.where(Task.priority == Priority(priority))
        
        tasks = session.exec(statement).all()
        return {"status": "success", "tasks": [t.dict() for t in tasks]}
