# Infrastructure AWS (Terraform) et déploiement

```
Navigateur ── HTTPS ──> CloudFront ──┬── /*      ──> S3 (frontend React, privé)
                                     └── /api/*  ──> ALB ──> ECS Fargate (Flask + gunicorn)
                                                                   │
                                                                   └──> RDS PostgreSQL 17 (sous-réseaux privés)
```

| Dossier | Contenu | Appliqué par |
|---|---|---|
| `bootstrap/` | bucket de l'état Terraform, dépôt ECR, accès OIDC GitHub → AWS (rôles `plan` et `deploy`) | toi, **une seule fois** |
| `app/` | VPC, ALB, ECS, RDS, S3, CloudFront | le pipeline, à chaque push sur `master` |

Le pipeline est dans [`.github/workflows/ci-cd.yml`](../.github/workflows/ci-cd.yml).

Points de conception :
- **Une seule adresse** : CloudFront sert le frontend et relaie `/api/*` vers l'ALB, comme nginx en local, donc pas de CORS.
- **Pas de NAT** (~35 $/mois) : les tâches Fargate sont dans les sous-réseaux publics avec une IP publique, mais n'acceptent que le trafic de l'ALB. La base est dans des sous-réseaux privés, sans route vers Internet.
- **L'ALB n'accepte que notre CloudFront** : adresses CloudFront seulement, plus un en-tête secret (`X-Origin-Verify`).
- **Aucun mot de passe dans le code** : RDS génère le mot de passe dans Secrets Manager ; ECS l'injecte dans le conteneur.
- **Schéma et données** : au démarrage, le conteneur crée les tables (PostgresStorage) puis `seed.py` importe `data.seed.json` si la base est vide (`seed_mode`).
- **Aucune clé AWS dans GitHub** : OIDC. Le rôle `plan` (lecture seule) sert aux pull requests ; le rôle `deploy` n'est accepté que pour l'environnement GitHub `dev`.

Coût approximatif en `ca-central-1`, avec les valeurs par défaut : **65 à 80 $/mois** (ALB ~20 $, Fargate 0,5 vCPU ~18 $, RDS db.t4g.micro ~18 $, IPv4 publiques ~11 $, le reste quelques dollars).

---

## 1. Une seule fois : bootstrap

Prérequis : [Terraform](https://developer.hashicorp.com/terraform/install) ≥ 1.10 et l'AWS CLI connectée à un compte avec des droits administrateur (`aws sts get-caller-identity`).

```powershell
cd C:\dev\modernisation\Evolve
terraform -chdir=infra/bootstrap init
terraform -chdir=infra/bootstrap apply
# Si le compte a déjà un fournisseur OIDC GitHub :
# terraform -chdir=infra/bootstrap apply -var create_github_oidc_provider=false
terraform -chdir=infra/bootstrap output
```

L'état du bootstrap reste local (`infra/bootstrap/terraform.tfstate`, ignoré par git) : le garder en lieu sûr.

## 2. Une seule fois : configuration GitHub

Dans le dépôt GitHub :
1. **Settings → Secrets and variables → Actions → Variables** : créer `AWS_REGION`, `TF_STATE_BUCKET`, `AWS_PLAN_ROLE_ARN`, `AWS_DEPLOY_ROLE_ARN` avec les sorties du bootstrap.
2. **Settings → Environments → New environment** : `dev`. Dans *Deployment branches and tags*, limiter à `master`. On peut aussi y exiger une approbation avant chaque déploiement.

## 3. Déployer

Pousser sur `master` (ou **Actions → CI/CD → Run workflow**). Le job « Déploiement AWS (dev) » :
1. construit l'image backend et la pousse dans ECR, avec le SHA du commit comme étiquette ;
2. lance `terraform apply`, qui crée l'infrastructure la première fois (~15 min, surtout RDS et CloudFront) puis met à jour la tâche ECS. ECS remplace les tâches sans interruption et revient à la version précédente si la nouvelle ne démarre pas ;
3. copie `frontend/dist` dans S3 et vide le cache CloudFront ;
4. vérifie `/api/storage`, `/api/shifts/shf_1/available-agents` et la page d'accueil.

L'adresse de l'application est affichée dans le résumé du job et par `terraform output app_url`.

## Commandes utiles (en local)

```powershell
cd C:\dev\modernisation\Evolve\infra\app
Copy-Item backend.hcl.example backend.hcl        # puis mettre le vrai nom du bucket
terraform init -backend-config=backend.hcl
terraform plan  -var backend_image_tag=<sha-déjà-dans-ECR>
terraform output

# Journaux du backend (seed, gunicorn, requêtes)
aws logs tail /ecs/evolve-dev-backend --follow

# Remettre les données d'origine : relancer les tâches avec SEED_MODE=always, puis revenir à if-empty
terraform apply -var backend_image_tag=<sha> -var seed_mode=always
terraform apply -var backend_image_tag=<sha>

# Tout supprimer (la base aussi, sauf si db_deletion_protection = true)
terraform destroy -var backend_image_tag=<sha>
```

Le mot de passe de la base est dans Secrets Manager (sortie `db_secret_arn`). La base n'est pas joignable depuis Internet : pour s'y connecter, passer par `aws ecs execute-command` ou un bastion (non fournis).

## Pour une vraie production

- `multi_az = true` et `db_deletion_protection = true` pour RDS, et `backend_desired_count` ≥ 2.
- Un nom de domaine : certificat ACM sur CloudFront et sur l'ALB (CloudFront → ALB en HTTPS).
- Un rôle `deploy` limité aux services utilisés au lieu d'`AdministratorAccess`.
- Un environnement `prod` : même dossier `app/` avec une autre clé d'état et d'autres variables, et une approbation dans GitHub.
