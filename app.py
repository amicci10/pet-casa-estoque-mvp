Python
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "pet-casa-mvp-secret-2026")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///pet_casa.db")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

class Produto(db.Model):
    __tablename__ = "produtos"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    categoria = db.Column(db.String(60), nullable=False)
    preco = db.Column(db.Float, nullable=False)
    saldo_atual = db.Column(db.Integer, nullable=False, default=0)
    estoque_minimo = db.Column(db.Integer, nullable=False, default=5)

class Pedido(db.Model):
    __tablename__ = "pedidos"
    id = db.Column(db.Integer, primary_key=True)
    cliente = db.Column(db.String(120), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Pendente")
    itens = db.relationship("ItemPedido", backref="pedido", lazy=True)

class ItemPedido(db.Model):
    __tablename__ = "itens_pedido"
    id = db.Column(db.Integer, primary_key=True)
    pedido_id = db.Column(db.Integer, db.ForeignKey("pedidos.id"), nullable=False)
    produto_id = db.Column(db.Integer, db.ForeignKey("produtos.id"), nullable=False)
    quantidade = db.Column(db.Integer, nullable=False)
    produto = db.relationship("Produto")

USUARIOS = {
    "gestor.demo": generate_password_hash("123456", method="pbkdf2:sha256")
}

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        usuario = request.form.get("usuario", "").strip()
        senha = request.form.get("senha", "")
        if usuario in USUARIOS and check_password_hash(USUARIOS[usuario], senha):
            session["usuario"] = usuario
            return redirect(url_for("painel"))
        flash("Credenciais inválidas. Verifique usuário e senha.", "danger")
    return render_template("index.html")

@app.route("/painel")
def painel():
    if "usuario" not in session:
        return redirect(url_for("index"))
    produtos = Produto.query.all()
    alertas = [p for p in produtos if p.saldo_atual <= p.estoque_minimo]
    pedidos = Pedido.query.order_by(Pedido.id.desc()).all()
    return render_template("painel.html", produtos=produtos, alertas=alertas, pedidos=pedidos)

@app.route("/pedido/novo", methods=["GET", "POST"])
def novo_pedido():
    if "usuario" not in session:
        return redirect(url_for("index"))
    produtos = Produto.query.all()
    if request.method == "POST":
        cliente = request.form.get("cliente", "").strip()
        produto_id = int(request.form.get("produto_id"))
        quantidade = int(request.form.get("quantidade"))
        produto = Produto.query.get_or_404(produto_id)

        if quantidade <= 0 or quantidade > produto.saldo_atual:
            flash(f"Saldo insuficiente: máximo {produto.saldo_atual} unidades disponíveis.", "danger")
            return render_template("novo_pedido.html", produtos=produtos)

        produto.saldo_atual -= quantidade
        pedido = Pedido(cliente=cliente, status="Pendente")
        db.session.add(pedido)
        db.session.flush()
        item = ItemPedido(pedido_id=pedido.id, produto_id=produto.id, quantidade=quantidade)
        db.session.add(item)
        db.session.commit()
        flash(f"Pedido #{pedido.id} registrado e saldo atualizado com sucesso!", "success")
        return redirect(url_for("painel"))
    return render_template("novo_pedido.html", produtos=produtos)

@app.route("/pedido/<int:pedido_id>/status", methods=["POST"])
def atualizar_status(pedido_id):
    if "usuario" not in session:
        return redirect(url_for("index"))
    pedido = Pedido.query.get_or_404(pedido_id)
    pedido.status = "Separado" if pedido.status == "Pendente" else "Entregue"
    db.session.commit()
    return redirect(url_for("painel"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        if not Produto.query.first():
            db.session.add_all([
                Produto(nome="Ração Cães Adultos 15kg", categoria="Rações", preco=119.90, saldo_atual=12, estoque_minimo=5),
                Produto(nome="Areia Higiênica 4kg", categoria="Higiene", preco=24.90, saldo_atual=3, estoque_minimo=5)
            ])
            db.session.commit()
    app.run(debug=True)
