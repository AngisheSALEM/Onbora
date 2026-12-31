import CoreWorkspaceView from './CoreWorkspaceView';
import type { Focus } from './coreWorkspaceTypes';

const FOCUS: Focus[] = ['risk', 'renewal', 'review', 'incomplete'];

export default async function CoreWorkspacePage({ searchParams }: { searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const { focus, account } = await searchParams;
  const id = Number(account);
  return <CoreWorkspaceView initialFocus={FOCUS.find(value => value === focus) ?? ''} initialAccount={Number.isInteger(id) && id > 0 ? id : null} />;
}
