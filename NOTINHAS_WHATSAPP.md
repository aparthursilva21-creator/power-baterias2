# Envio rápido de comprovantes

Após finalizar a venda ou abrir uma nota no histórico, digitar o WhatsApp do cliente com DDD e confirmar o campo (Enter ou sair do campo). O sistema prepara o PDF e exibe um único botão para abrir a conversa com mensagem e link de download. O vendedor confirma o destinatário e envia no WhatsApp Business ativo. Não é possível anexar diretamente um PDF ao abrir uma conversa específica por wa.me sem API. O PDF direto e download ficam em Outras opções.

## Ativação segura (pendente)
Projeto correto: pzyxmzhfqzfebzxpgkyy. Não usar o projeto pbEws.
1. Revisar credenciais de vendedores atualmente no código; rotacionar e migrar para armazenamento seguro antes de liberar comprovantes reais.
2. Criar bucket privado comprovantes-whatsapp, somente application/pdf, com limite de tamanho apropriado. Criar usuário técnico dedicado no Supabase Auth. Revisar políticas existentes (inclusive políticas permissivas que poderiam liberar outros acessos). Aplicar políticas restritas ao UUID desse usuário exclusivamente no bucket indicado. Nunca liberar acesso anônimo a objetos.
3. Exemplos SQL, revisar e substituir UUID antes de aplicar:
```sql
create policy "notinhas_tecnico_bucket_select" on storage.buckets for select to authenticated
using (id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-TECNICO'::uuid);
create policy "notinhas_tecnico_insert" on storage.objects for insert to authenticated
with check (bucket_id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-TECNICO'::uuid);
create policy "notinhas_tecnico_select" on storage.objects for select to authenticated
using (bucket_id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-TECNICO'::uuid);
create policy "notinhas_tecnico_delete" on storage.objects for delete to authenticated
using (bucket_id = 'comprovantes-whatsapp' and (select auth.uid()) = 'UUID-TECNICO'::uuid);
```
4. Configurar NOTINHA_STORAGE_EMAIL e NOTINHA_STORAGE_PASSWORD apenas nos Secrets da hospedagem Streamlit, nunca no código. Testar com dados fictícios. NOTINHA_LINK_HABILITADO = true apenas depois da validação de segurança e funcionamento.
5. Os links expiram em 24 horas. Qualquer pessoa que receba o link poderá acessá-lo enquanto válido. Configurar rotina de remoção via Storage API após expiração (expiração não remove arquivo) e monitorar franquia do plano. Nunca apagar diretamente storage.objects por SQL.
6. Testar link sem assinatura, acesso anônimo, link assinado, download e expiração. Verificar que o usuário técnico não pode acessar outros recursos indevidos. Testar venda isolada e reabertura no histórico, iPhone, Android e PC. Não inserir venda falsa na produção. Sem configuração, o link fica desativado.

A branch não está publicada; nenhuma modificação de banco foi feita.
