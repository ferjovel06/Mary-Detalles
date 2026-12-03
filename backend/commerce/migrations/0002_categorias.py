import django.db.models.deletion
from django.db import migrations, models
from django.db.models.functions import Lower


def link_categories(apps, schema_editor):
    Categoria = apps.get_model("commerce", "Categoria")
    Producto = apps.get_model("commerce", "Producto")
    db = schema_editor.connection.alias
    categories = Categoria.objects.using(db)
    products = Producto.objects.using(db)
    ids = {}
    for old_name in products.values_list("categoria_legacy", flat=True).order_by().distinct():
        name = old_name.strip() or "Sin categoría"
        key = name.casefold()
        if key not in ids:
            ids[key] = categories.create(nombre=name).pk
        products.filter(categoria_legacy=old_name).update(categoria_id=ids[key])


def restore_names(apps, schema_editor):
    Categoria = apps.get_model("commerce", "Categoria")
    Producto = apps.get_model("commerce", "Producto")
    db = schema_editor.connection.alias
    for category_id, name in Categoria.objects.using(db).values_list("pk", "nombre").iterator():
        Producto.objects.using(db).filter(categoria_id=category_id).update(categoria_legacy=name)


class Migration(migrations.Migration):
    dependencies = [("commerce", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Categoria",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nombre", models.CharField(max_length=100)),
                ("descripcion", models.TextField(blank=True, max_length=500)),
                ("activa", models.BooleanField(default=True)),
            ],
            options={
                "ordering": ("nombre", "pk"), "verbose_name": "categoría", "verbose_name_plural": "categorías",
                "constraints": [models.UniqueConstraint(Lower("nombre"), name="commerce_categoria_nombre_unico")],
            },
        ),
        migrations.RenameField(model_name="producto", old_name="categoria", new_name="categoria_legacy"),
        migrations.AddField(
            model_name="producto", name="categoria",
            field=models.ForeignKey(
                null=True, on_delete=django.db.models.deletion.PROTECT, related_name="productos", to="commerce.categoria",
            ),
        ),
        migrations.RunPython(link_categories, restore_names),
        migrations.AlterField(
            model_name="producto", name="categoria",
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="productos", to="commerce.categoria"),
        ),
        migrations.RemoveField(model_name="producto", name="categoria_legacy"),
    ]
