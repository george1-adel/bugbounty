"""
Dork database — curated queries extracted from githubdork.md.

Organized by category with templates that accept target identifiers.
The {target} placeholder is replaced at runtime with the actual domain/org/company.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Dork:
    """A single dork query template."""
    template: str
    category: str
    secret_types: list[str]
    description: str = ""
    priority: int = 1  # 1=high, 2=medium, 3=low

    def render(self, target: str, github_org: Optional[str] = None) -> str:
        """Render the template with a target identifier."""
        q = self.template
        q = q.replace("{target}", target)
        if github_org:
            q = q.replace("{org}", github_org)
        elif "{org}" in q:
            return ""  # Can't render org-specific dork without org
        return q


# ---------------------------------------------------------------------------
# Organization-scoped dorks (require a GitHub org name)
# ---------------------------------------------------------------------------

ORG_DORKS = [
    Dork('org:{org} "api_key"', "org_secrets", ["GENERIC_API_KEY"], "API keys in org repos", 1),
    Dork('org:{org} "api_secret"', "org_secrets", ["GENERIC_API_SECRET"], "API secrets in org", 1),
    Dork('org:{org} "aws_access_key_id"', "org_aws", ["AWS_ACCESS_KEY"], "AWS keys in org", 1),
    Dork('org:{org} "aws_secret_access_key"', "org_aws", ["AWS_SECRET_KEY"], "AWS secrets in org", 1),
    Dork('org:{org} "password" filename:.env', "org_env", ["HARDCODED_PASSWORD"], "Passwords in .env", 1),
    Dork('org:{org} filename:.env', "org_env", ["GENERIC_SECRET"], "All .env files in org", 1),
    Dork('org:{org} filename:config.json "password"', "org_config", ["HARDCODED_PASSWORD"], "Config passwords", 1),
    Dork('org:{org} extension:pem', "org_keys", ["PRIVATE_KEY_RSA"], "PEM files in org", 1),
    Dork('org:{org} filename:id_rsa', "org_keys", ["PRIVATE_KEY_RSA"], "RSA keys in org", 1),
    Dork('org:{org} "sk_live_"', "org_stripe", ["STRIPE_SECRET_KEY"], "Stripe live keys", 1),
    Dork('org:{org} "ghp_"', "org_github", ["GITHUB_TOKEN"], "GitHub PATs in org", 1),
    Dork('org:{org} "xoxb-" OR "xoxp-"', "org_slack", ["SLACK_TOKEN"], "Slack tokens in org", 1),
    Dork('org:{org} "SG."', "org_sendgrid", ["SENDGRID_API_KEY"], "SendGrid keys", 2),
    Dork('org:{org} "AKIA"', "org_aws", ["AWS_ACCESS_KEY"], "AWS access key IDs", 1),
    Dork('org:{org} "private_key"', "org_keys", ["PRIVATE_KEY_RSA"], "Private keys", 2),
    Dork('org:{org} "client_secret"', "org_oauth", ["OAUTH_CLIENT_SECRET"], "OAuth secrets", 1),
    Dork('org:{org} filename:.git-credentials', "org_git", ["GENERIC_SECRET"], "Git credentials", 1),
    Dork('org:{org} filename:.htpasswd', "org_auth", ["HARDCODED_PASSWORD"], "htpasswd files", 1),
    Dork('org:{org} filename:.npmrc "_auth"', "org_npm", ["NPM_TOKEN"], "NPM auth", 2),
    Dork('org:{org} filename:.dockercfg "auth"', "org_docker", ["DOCKER_AUTH"], "Docker auth", 2),
    Dork('org:{org} filename:wp-config.php', "org_wp", ["DATABASE_PASSWORD"], "WordPress config", 2),
    Dork('org:{org} "https://hooks.slack.com/services/"', "org_slack", ["SLACK_WEBHOOK"], "Slack webhooks", 1),
    Dork('org:{org} filename:settings.py "SECRET_KEY"', "org_django", ["GENERIC_SECRET"], "Django keys", 2),
    Dork('org:{org} filename:master.key path:config', "org_rails", ["GENERIC_SECRET"], "Rails master keys", 1),
    Dork('org:{org} "BEGIN RSA PRIVATE KEY"', "org_keys", ["PRIVATE_KEY_RSA"], "RSA private keys", 1),
    Dork('org:{org} "jdbc:mysql://" "password"', "org_db", ["DATABASE_CONNECTION_STRING"], "MySQL JDBC", 2),
    Dork('org:{org} "mongodb+srv://"', "org_db", ["DATABASE_CONNECTION_STRING"], "MongoDB connection", 2),
    Dork('org:{org} filename:credentials "aws_access_key_id"', "org_aws", ["AWS_ACCESS_KEY"], "AWS credentials file", 1),
    Dork('org:{org} filename:.s3cfg', "org_aws", ["AWS_SECRET_KEY"], "S3 config", 2),
    Dork('org:{org} filename:.bash_profile "aws"', "org_aws", ["AWS_ACCESS_KEY"], "AWS in bash profile", 2),
    Dork('org:{org} "Authorization: Bearer"', "org_auth", ["GENERIC_API_KEY"], "Bearer tokens", 2),
    Dork('org:{org} "token" filename:.bash_history', "org_auth", ["GENERIC_SECRET"], "Tokens in bash history", 1),
]

# ---------------------------------------------------------------------------
# Domain/target-scoped dorks
# ---------------------------------------------------------------------------

DOMAIN_DORKS = [
    Dork('"{target}" password', "domain_cred", ["HARDCODED_PASSWORD"], "Passwords mentioning target", 1),
    Dork('"{target}" secret', "domain_cred", ["GENERIC_SECRET"], "Secrets mentioning target", 1),
    Dork('"{target}" api_key', "domain_cred", ["GENERIC_API_KEY"], "API keys for target", 1),
    Dork('"{target}" token', "domain_cred", ["GENERIC_API_KEY"], "Tokens for target", 1),
    Dork('"{target}" password language:python', "domain_lang", ["HARDCODED_PASSWORD"], "Python passwords", 2),
    Dork('"{target}" password language:bash', "domain_lang", ["HARDCODED_PASSWORD"], "Bash passwords", 2),
    Dork('"{target}" password language:ruby', "domain_lang", ["HARDCODED_PASSWORD"], "Ruby passwords", 2),
    Dork('"{target}" password language:java', "domain_lang", ["HARDCODED_PASSWORD"], "Java passwords", 2),
    Dork('"{target}" password language:php', "domain_lang", ["HARDCODED_PASSWORD"], "PHP passwords", 2),
    Dork('"{target}" send_keys', "domain_cred", ["HARDCODED_PASSWORD"], "Send keys", 2),
    Dork('"{target}" Authorization_bearer:', "domain_auth", ["GENERIC_API_KEY"], "Bearer auth", 2),
    Dork('"{target}" admin password', "domain_cred", ["HARDCODED_PASSWORD"], "Admin passwords", 1),
    Dork('"{target}" ldap password', "domain_cred", ["LDAP_PASSWORD"], "LDAP passwords", 2),
    Dork('"{target}" ftp', "domain_cred", ["HARDCODED_PASSWORD"], "FTP credentials", 2),
    Dork('"{target}" ssh', "domain_cred", ["SSH_PASSWORD"], "SSH credentials", 2),
    Dork('"{target}" SAML', "domain_auth", ["GENERIC_SECRET"], "SAML configuration", 2),
    Dork('"{target}" oauth', "domain_auth", ["OAUTH_CLIENT_SECRET"], "OAuth secrets", 2),
    Dork('"{target}" credentials', "domain_cred", ["GENERIC_SECRET"], "Credentials", 1),
    Dork('"{target}" connectionstring', "domain_db", ["DATABASE_CONNECTION_STRING"], "DB connections", 2),
    Dork('"{target}" aws_secret_access_key', "domain_aws", ["AWS_SECRET_KEY"], "AWS secrets", 1),
    Dork('"{target}" DB_PASSWORD', "domain_db", ["DATABASE_PASSWORD"], "DB passwords", 1),
    Dork('"@{target}" token', "domain_email", ["GENERIC_API_KEY"], "Email-domain tokens", 2),
    Dork('"@{target}" password', "domain_email", ["HARDCODED_PASSWORD"], "Email-domain passwords", 2),
    # Internal infrastructure dorks
    Dork('"{target}.atlassian" password', "domain_infra", ["HARDCODED_PASSWORD"], "Atlassian passwords", 2),
    Dork('"{target}.okta" password', "domain_infra", ["HARDCODED_PASSWORD"], "Okta passwords", 2),
    Dork('"corp.{target}" password', "domain_infra", ["HARDCODED_PASSWORD"], "Corp passwords", 2),
    Dork('"jira.{target}" password', "domain_infra", ["HARDCODED_PASSWORD"], "Jira passwords", 2),
    Dork('"{target}.onelogin" password', "domain_infra", ["HARDCODED_PASSWORD"], "OneLogin passwords", 2),
    Dork('"{target}.service-now" password', "domain_infra", ["HARDCODED_PASSWORD"], "ServiceNow passwords", 2),
]

# ---------------------------------------------------------------------------
# Credential pattern dorks (not target-specific — run globally, filter later)
# ---------------------------------------------------------------------------

SECRET_PATTERN_DORKS = [
    Dork('"api_key" filename:.env', "secret_env", ["GENERIC_API_KEY"], "API keys in .env files", 1),
    Dork('"AKIA" extension:py', "secret_aws", ["AWS_ACCESS_KEY"], "AWS keys in Python", 1),
    Dork('"AKIA" extension:json', "secret_aws", ["AWS_ACCESS_KEY"], "AWS keys in JSON", 1),
    Dork('"sk_live_" extension:js', "secret_stripe", ["STRIPE_SECRET_KEY"], "Stripe live keys in JS", 1),
    Dork('"ghp_" filename:.env', "secret_github", ["GITHUB_TOKEN"], "GitHub PATs in .env", 1),
    Dork('"xoxb-" OR "xoxp-" extension:json', "secret_slack", ["SLACK_TOKEN"], "Slack tokens in JSON", 1),
    Dork('"AIza" extension:json', "secret_google", ["GCP_API_KEY"], "Google API keys in JSON", 2),
    Dork('"SG." extension:env', "secret_sendgrid", ["SENDGRID_API_KEY"], "SendGrid keys in .env", 2),
    Dork('"DB_PASSWORD" extension:env', "secret_db", ["DATABASE_PASSWORD"], "DB passwords in .env", 1),
    Dork('"BEGIN RSA PRIVATE KEY" extension:pem', "secret_keys", ["PRIVATE_KEY_RSA"], "RSA private keys", 1),
    Dork('"BEGIN OPENSSH PRIVATE KEY"', "secret_keys", ["PRIVATE_KEY_OPENSSH"], "OpenSSH private keys", 1),
    Dork('filename:id_rsa', "secret_keys", ["PRIVATE_KEY_RSA"], "RSA key files", 1),
    Dork('"password" filename:.env', "secret_env", ["HARDCODED_PASSWORD"], "Passwords in .env", 1),
    Dork('"Authorization: Bearer" extension:js', "secret_auth", ["GENERIC_API_KEY"], "Bearer tokens in JS", 2),
    Dork('filename:.bash_history', "secret_history", ["GENERIC_SECRET"], "Bash history files", 2),
    Dork('filename:.git-credentials', "secret_git", ["GENERIC_SECRET"], "Git credential files", 1),
    Dork('"https://hooks.slack.com/services/"', "secret_slack", ["SLACK_WEBHOOK"], "Slack webhooks", 1),
    Dork('filename:.pgpass', "secret_db", ["DATABASE_PASSWORD"], "PostgreSQL password files", 2),
    Dork('filename:sftp-config.json', "secret_ftp", ["HARDCODED_PASSWORD"], "SFTP config files", 2),
    Dork('filename:secrets.yml password', "secret_yaml", ["HARDCODED_PASSWORD"], "Secrets YAML", 2),
]

# ---------------------------------------------------------------------------
# File-specific dorks (sensitive config files)
# ---------------------------------------------------------------------------

FILE_DORKS = [
    Dork('filename:.env DB_USERNAME NOT homestead', "file_env", ["DATABASE_PASSWORD"], ".env with DB user", 2),
    Dork('filename:.env MAIL_HOST=smtp.gmail.com', "file_env", ["SMTP_PASSWORD"], ".env with SMTP", 2),
    Dork('filename:config.json auths', "file_docker", ["DOCKER_AUTH"], "Docker config auths", 2),
    Dork('filename:configuration.php JConfig password', "file_joomla", ["DATABASE_PASSWORD"], "Joomla config", 2),
    Dork('filename:config.php dbpasswd', "file_php", ["DATABASE_PASSWORD"], "PHP DB password", 2),
    Dork('filename:prod.exs NOT prod.secret.exs', "file_elixir", ["GENERIC_SECRET"], "Elixir prod config", 3),
    Dork('filename:prod.secret.exs', "file_elixir", ["GENERIC_SECRET"], "Elixir secrets", 2),
    Dork('filename:.esmtprc password', "file_smtp", ["SMTP_PASSWORD"], "ESMTP config", 2),
    Dork('extension:json googleusercontent client_secret', "file_google", ["OAUTH_CLIENT_SECRET"], "Google OAuth JSON", 1),
    Dork('filename:shadow path:etc', "file_shadow", ["HARDCODED_PASSWORD"], "Shadow password files", 1),
    Dork('filename:robomongo.json', "file_db", ["DATABASE_CONNECTION_STRING"], "Robomongo config", 3),
    Dork('filename:filezilla.xml Pass', "file_ftp", ["HARDCODED_PASSWORD"], "FileZilla passwords", 3),
    Dork('filename:recentservers.xml Pass', "file_ftp", ["HARDCODED_PASSWORD"], "FTP recent servers", 3),
    Dork('filename:logins.json', "file_browser", ["HARDCODED_PASSWORD"], "Browser saved logins", 1),
    Dork('filename:github-recovery-codes.txt', "file_recovery", ["GITHUB_TOKEN"], "GitHub recovery codes", 1),
    Dork('filename:gitlab-recovery-codes.txt', "file_recovery", ["GITLAB_TOKEN"], "GitLab recovery codes", 1),
    Dork('filename:discord_backup_codes.txt', "file_recovery", ["DISCORD_TOKEN"], "Discord backup codes", 2),
    Dork('"api_hash" "api_id"', "file_telegram", ["GENERIC_API_KEY"], "Telegram API credentials", 2),
    Dork('HEROKU_API_KEY language:shell', "file_heroku", ["HEROKU_API_KEY"], "Heroku keys in shell", 2),
    Dork('HOMEBREW_GITHUB_API_TOKEN language:shell', "file_homebrew", ["GITHUB_TOKEN"], "Homebrew GitHub token", 3),
    Dork('PT_TOKEN language:bash', "file_pivotal", ["GENERIC_API_KEY"], "Pivotal Tracker token", 3),
]


def get_dorks_for_mode(mode: str) -> list[Dork]:
    """Get the appropriate dork list for a given mode."""
    if mode == "recon":
        return []  # Recon uses repo/org search, not dorks
    elif mode == "dork":
        return ORG_DORKS + DOMAIN_DORKS + SECRET_PATTERN_DORKS + FILE_DORKS
    elif mode == "secrets":
        return ORG_DORKS + DOMAIN_DORKS + SECRET_PATTERN_DORKS
    elif mode == "full":
        return ORG_DORKS + DOMAIN_DORKS + SECRET_PATTERN_DORKS + FILE_DORKS
    return []


def get_all_dorks() -> list[Dork]:
    """Get all available dorks."""
    return ORG_DORKS + DOMAIN_DORKS + SECRET_PATTERN_DORKS + FILE_DORKS
