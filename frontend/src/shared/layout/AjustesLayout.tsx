import { ChevronLeft } from "lucide-react";
import { Link, Outlet, useLocation } from "react-router-dom";

export function AjustesLayout() {
    const { pathname } = useLocation();
    const naRaiz = pathname.replace(/\/$/, "") === "/admin/ajustes";

    return (
        <>
            {!naRaiz && (
                <Link
                    to="/admin/ajustes"
                    className="-ml-1 mt-2 inline-flex min-h-11 items-center gap-0.5 font-bold text-marca-forte lg:hidden"
                >
                    <ChevronLeft className="size-5" aria-hidden />
                    Ajustes
                </Link>
            )}
            <Outlet />
        </>
    );
}
