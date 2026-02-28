/**
 * MindCard Component - Displays a mind profile card
 * UX: Micro-interactions, enriched data from profile, hover effects
 */

'use client';

import { Brain, Calendar, Star, TrendingUp, Users } from 'lucide-react';
import { Mind, ProfileAggregated } from '@/lib/api';
import clsx from 'clsx';

interface MindCardProps {
  mind: Mind;
  onClick?: () => void;
  selected?: boolean;
  /** Optional enrichment data from /v1/minds/{id}/profile */
  profileData?: ProfileAggregated | null;
}

export function MindCard({ mind, onClick, selected, profileData }: MindCardProps) {
  // Use profile data for enrichment when available (Bug 2 fix: /v1/minds endpoint returns empty cognitive_profile)
  const obsessionCount = profileData?.obsessions?.length || mind.obsessions?.length || 0;
  const valueCount = Object.keys(profileData?.values || mind.values || {}).length;
  const driversCount = profileData?.drivers?.length || mind.cognitive_profile?.drivers?.length || 0;

  // Use enriched obsessions array
  const obsessions = profileData?.obsessions?.length ? profileData.obsessions : (mind.obsessions || []);

  return (
    <div
      onClick={onClick}
      className={clsx(
        'bg-card rounded-xl p-5 border cursor-pointer transition-all duration-200',
        'hover:border-primary hover:shadow-lg hover:shadow-primary/10 hover:scale-[1.02]',
        selected ? 'border-primary ring-1 ring-primary' : 'border-border'
      )}
    >
      {/* Header */}
      <div className="flex items-start justify-between mb-4">
        <div className="flex items-center gap-3">
          {profileData?.photo_url || mind.photo_url ? (
            <div className="w-12 h-12 rounded-full overflow-hidden border-2 border-primary/20">
              <img
                src={profileData?.photo_url || mind.photo_url}
                alt={mind.name}
                className="w-full h-full object-cover"
              />
            </div>
          ) : (
            <div className="w-12 h-12 rounded-full bg-gradient-to-br from-primary to-primary/60 flex items-center justify-center">
              <Brain className="w-6 h-6 text-white" />
            </div>
          )}
          <div>
            <h3 className="font-semibold text-lg">{mind.name}</h3>
            <p className="text-muted-foreground text-sm">@{mind.slug}</p>
          </div>
        </div>
        {mind.is_public && (
          <span className="px-2 py-1 bg-green-500/20 text-green-400 text-xs rounded-full">
            Público
          </span>
        )}
      </div>

      {/* Description */}
      {mind.description && (
        <p className="text-foreground/70 text-sm mb-4 line-clamp-2">{mind.description}</p>
      )}

      {/* Stats */}
      <div className="grid grid-cols-3 gap-3 mb-4">
        <div className="bg-secondary rounded-lg p-3 text-center">
          <Star className="w-4 h-4 text-yellow-500 mx-auto mb-1" />
          <p className="text-lg font-semibold">{obsessionCount}</p>
          <p className="text-xs text-muted-foreground">Obsessões</p>
        </div>
        <div className="bg-secondary rounded-lg p-3 text-center">
          <TrendingUp className="w-4 h-4 text-blue-500 mx-auto mb-1" />
          <p className="text-lg font-semibold">{valueCount}</p>
          <p className="text-xs text-muted-foreground">Valores</p>
        </div>
        <div className="bg-secondary rounded-lg p-3 text-center">
          <Users className="w-4 h-4 text-purple-500 mx-auto mb-1" />
          <p className="text-lg font-semibold">{driversCount}</p>
          <p className="text-xs text-muted-foreground">Drivers</p>
        </div>
      </div>

      {/* Obsessions Tags */}
      {obsessions.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {obsessions.slice(0, 3).map((obsession, i) => (
            <span
              key={i}
              className="px-2 py-1 bg-primary/20 text-primary text-xs rounded-full"
            >
              {obsession}
            </span>
          ))}
          {obsessions.length > 3 && (
            <span className="px-2 py-1 bg-secondary text-muted-foreground text-xs rounded-full">
              +{obsessions.length - 3} mais
            </span>
          )}
        </div>
      )}

      {/* Footer */}
      <div className="flex items-center gap-2 mt-4 pt-4 border-t border-border text-muted-foreground text-xs">
        <Calendar className="w-3 h-3" />
        <span>
          Criado em {new Date(mind.created_at).toLocaleDateString('pt-BR')}
        </span>
      </div>
    </div>
  );
}

export default MindCard;
