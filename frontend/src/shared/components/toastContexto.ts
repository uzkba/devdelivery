import { createContext, useContext } from "react";

export const ToastContexto = createContext<(mensagem: string) => void>(() => {});

export const useToast = () => useContext(ToastContexto);