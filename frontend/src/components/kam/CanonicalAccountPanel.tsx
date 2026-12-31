"use client";

import CoreAccountDetails from './CoreAccountDetails';

export default function CanonicalAccountPanel({ accountId }: { accountId: string }) {
  return <CoreAccountDetails key={accountId} accountId={Number(accountId)} />;
}
