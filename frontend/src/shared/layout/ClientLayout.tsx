import { Bell, ClipboardList, Home, ShoppingCart, User } from "lucide-react";
import { NavLink, Outlet, useParams } from "react-router-dom";
import { useQuantidadeSacola } from "@/features/cliente/sacola/useQuantidadeSacola";
import { IconeBotao } from "@/shared/components";
import { cn } from "@/shared/lib/cn";

export function ClientLayout() {
    const { slug = "" } = useParams();
    const base = `/${slug}`;
    const qtdSacola = useQuantidadeSacola();

    const abas = [
        { para: base, rotulo: "Início", icone: Home, fim: true },
        { para: `${base}/pedidos`, rotulo: "Pedidos", icone: ClipboardList },
        { para: `${base}/conta`, rotulo: "Conta", icone: User },
    ];

    return (
        <div className="mx-auto min-h-dvh w-full max-w-120 bg-fundo pb-37.5">
            <header className="sticky top-0 z-20 flex items-center gap-3 bg-fundo px-5 pb-2 pt-[calc(env(safe-area-inset-top,0px)+14px)]">
                <button
                    type="button"
                    aria-label="Alterar endereço de entrega"
                    className="min-w-0 flex-1 text-left"
                >
                    <small className="block text-xs text-texto-suave">
                        Entregar em
                    </small>
                    {/* endereço padrão da conta entra na F4/F5 */}
                    <b className="block truncate font-bold">
                        Escolher endereço ▾
                    </b>
                </button>
                <IconeBotao rotulo="Notificações">
                    <Bell className="size-5.5" />
                </IconeBotao>
                <IconeBotao
                    rotulo="Carrinho"
                    para={`${base}/sacola`}
                    badge={qtdSacola}
                >
                    <ShoppingCart className="size-5.5" />
                </IconeBotao>
            </header>

            <main>
                <Outlet />
            </main>

            <nav
                aria-label="Navegação principal"
                className="fixed bottom-0 left-1/2 z-25 flex w-[min(480px,100%)] -translate-x-1/2 border-t border-borda bg-superficie px-3 pt-2 pb-[calc(8px+env(safe-area-inset-bottom,0px))]"
            >
                {abas.map(({ para, rotulo, icone: Icone, fim }) => (
                    <NavLink
                        key={para}
                        to={para}
                        end={fim}
                        className={({ isActive }) =>
                            cn(
                                "flex flex-1 flex-col items-center gap-0.75 py-1.5 text-xs",
                                isActive
                                    ? "font-bold text-marca-forte"
                                    : "font-medium text-texto-suave",
                            )
                        }
                    >
                        <Icone className="size-6" />
                        {rotulo}
                    </NavLink>
                ))}
            </nav>
        </div>
    );
}
