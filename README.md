# django-base

Django Base Project

## Testes

Instale as dependências de desenvolvimento:

```sh
pip install -r requirements.dev.txt
```

O `docker-compose` inicia o servidor de navegador Playwright junto com o serviço web. Execute os testes Django (incluindo os fluxos de navegador com JavaScript ligado e desligado) com:

```sh
docker compose run --rm web python manage.py test
```

```sh
pipx run django startproject --template=https://github.com/dannluciano/django-base/archive/refs/heads/main.zip project_name
```

```sh
cd project_name
```

```sh
mv {{project_name}} project_name
```
