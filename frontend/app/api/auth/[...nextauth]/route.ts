import NextAuth from 'next-auth';
import { authOptions } from '@/lib/auth';

const handler = NextAuth(authOptions);

// Only export GET and POST — no other named exports allowed in App Router route files
export { handler as GET, handler as POST };
