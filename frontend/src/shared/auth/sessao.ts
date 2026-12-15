const CHAVE = "nexus.admin.token";

// Atalho só para desenvolvimento, até existir a tela de login do painel.
// Em build de produção `import.meta.env.DEV` é false e o atalho some.
const tokenDeDesenvolvimento = (): string | null =>
    import.meta.env.DEV ? (import.meta.env.VITE_DEV_ADMIN_TOKEN ?? null) : null;

export function lerTokenAdmin(): string | null {
    try {
        return sessionStorage.getItem(CHAVE) ?? tokenDeDesenvolvimento();
    } catch {
        return tokenDeDesenvolvimento();
    }
}

export function salvarTokenAdmin(token: string): void {
    try {
        sessionStorage.setItem(CHAVE, token);
    } catch {
        /* armazenamento indisponível: a sessão vale só até recarregar */
    }
}

export function limparTokenAdmin(): void {
    try {
        sessionStorage.removeItem(CHAVE);
    } catch {
        /* nada a limpar */
    }
}