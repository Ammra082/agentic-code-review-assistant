import 'next-auth';
import 'next-auth/jwt';

// Extend the built-in NextAuth Session and JWT types to include our accessToken
declare module 'next-auth' {
  interface Session {
    accessToken?: string;
  }
}

declare module 'next-auth/jwt' {
  interface JWT {
    accessToken?: string;
  }
}
