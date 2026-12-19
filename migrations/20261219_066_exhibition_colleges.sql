-- NULL keeps current and future colleges eligible. This affects admissions only.
set local lock_timeout = '5s';
alter table public.exhibitions
    add column allowed_colleges text[],
    add constraint exhibitions_allowed_colleges_check check (
        allowed_colleges is null or (
            cardinality(allowed_colleges) between 1 and 13
            and array_ndims(allowed_colleges) = 1
            and allowed_colleges <@ array[
                'islamic-studies',
                'science-technology',
                'agriculture',
                'finance-management',
                'nursing',
                'humanities-education',
                'pharmacy',
                'law-political-science',
                'information-technology',
                'graduate-studies',
                'medicine',
                'professions-applied-sciences',
                'applied-health-sciences'
            ]::text[]
        )
    );
