import { BrowserRouter, Route, Routes } from "react-router-dom";
import { ToastProvider } from "@/shared/components";
import { AdminLayout } from "@/shared/layout/AdminLayout";
import { AjustesMenu } from "@/shared/layout/AjustesMenu";
import { AjustesLayout } from "@/shared/layout/AjustesLayout";
import { ClientLayout } from "@/shared/layout/ClientLayout";
import { PaginaEmConstrucao as P } from "@/shared/layout/PaginaEmConstrucao";

export default function App() {
    return (
        <ToastProvider>
            <BrowserRouter>
                <Routes>
                    {/* "admin" não pode ser slug de restaurante */}
                    <Route path="/admin" element={<AdminLayout />}>
                        <Route index element={<P titulo="Hoje" />} />
                        <Route
                            path="pedidos"
                            element={<P titulo="Pedidos" />}
                        />
                        <Route
                            path="cardapio"
                            element={<P titulo="Cardápio" />}
                        />
                        <Route path="caixa" element={<P titulo="Caixa" />} />
                        <Route path="ajustes" element={<AjustesLayout />}>
                            <Route index element={<AjustesMenu />} />
                            <Route
                                path="dados"
                                element={<P titulo="Dados e horários" />}
                            />
                            <Route
                                path="entrega"
                                element={<P titulo="Entrega" />}
                            />
                            <Route
                                path="equipe"
                                element={<P titulo="Equipe" />}
                            />
                            <Route
                                path="conta"
                                element={<P titulo="Conta" />}
                            />
                        </Route>
                    </Route>

                    <Route path="/:slug" element={<ClientLayout />}>
                        <Route index element={<P titulo="Início" />} />
                        <Route
                            path="pedidos"
                            element={<P titulo="Pedidos" />}
                        />
                        <Route path="conta" element={<P titulo="Conta" />} />
                        <Route path="sacola" element={<P titulo="Sacola" />} />
                    </Route>

                    <Route
                        path="*"
                        element={<P titulo="Página não encontrada" />}
                    />
                </Routes>
            </BrowserRouter>
        </ToastProvider>
    );
}
