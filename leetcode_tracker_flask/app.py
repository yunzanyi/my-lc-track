from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import pandas as pd
import plotly.express as px
import json
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'stuleetcode2025'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///leetcode.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# 数据库模型
class Problem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    num = db.Column(db.String(20), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    difficulty = db.Column(db.String(20), nullable=False)
    tags = db.Column(db.String(200))
    date = db.Column(db.Date, nullable=False)
    time_spent = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f'<Problem {self.num}>'


# 创建数据库
with app.app_context():
    db.create_all()


@app.route('/')
def index():
    problems = Problem.query.order_by(Problem.date.desc()).all()

    # 新增：处理第一次没有数据的情况
    if not problems:
        return render_template('index.html',
                               problems=[],
                               total=0,
                               easy=0,
                               medium=0,
                               hard=0,
                               df=pd.DataFrame())

    df = pd.DataFrame([{
        '题号': p.num, '标题': p.title, '难度': p.difficulty,
        '标签': p.tags or '', '完成日期': p.date, '耗时': p.time_spent
    } for p in problems])

    total = len(df)
    easy = len(df[df['难度'] == 'Easy'])
    medium = len(df[df['难度'] == 'Medium'])
    hard = len(df[df['难度'] == 'Hard'])

    return render_template('index.html', problems=problems, total=total, easy=easy, medium=medium, hard=hard, df=df)


@app.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        try:
            new_problem = Problem(
                num=request.form['num'],
                title=request.form['title'],
                difficulty=request.form['difficulty'],
                tags=request.form['tags'],
                date=datetime.strptime(request.form['date'], '%Y-%m-%d').date(),
                time_spent=int(request.form['time_spent'])
            )
            db.session.add(new_problem)
            db.session.commit()
            flash('✅ 添加成功！', 'success')
        except Exception as e:
            flash('❌ 添加失败，请检查输入', 'danger')
        return redirect(url_for('index'))

    today = datetime.today().strftime('%Y-%m-%d')
    return render_template('add.html', today=today)


@app.route('/delete/<int:pid>')
def delete(pid):
    problem = Problem.query.get_or_404(pid)
    db.session.delete(problem)
    db.session.commit()
    flash('🗑️ 删除成功！', 'success')
    return redirect(url_for('index'))


@app.route('/dashboard')
def dashboard():
    problems = Problem.query.all()
    if not problems:
        return render_template('dashboard.html', pie_json=None, bar_json=None)

    df = pd.DataFrame([{
        '难度': p.difficulty,
        '完成日期': p.date,
        '耗时': p.time_spent
    } for p in problems])

    # 难度饼图
    pie_fig = px.pie(df, names='难度', title='难度分布', color_discrete_sequence=px.colors.sequential.Blues)
    pie_json = json.dumps(pie_fig, cls=px.utils.PlotlyJSONEncoder)

    # 每日趋势
    df['完成日期'] = pd.to_datetime(df['完成日期'])
    daily = df.groupby('完成日期').size().reset_index(name='数量')
    bar_fig = px.bar(daily, x='完成日期', y='数量', title='每日刷题趋势')
    bar_json = json.dumps(bar_fig, cls=px.utils.PlotlyJSONEncoder)

    return render_template('dashboard.html', pie_json=pie_json, bar_json=bar_json)


if __name__ == '__main__':
    # 自动创建templates和static文件夹（第一次运行会自动创建）
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    app.run(debug=True)